"""Os 40 territórios de BH e o que se sabe de cada um, para o "Meu território" do site.

Junta fontes abertas da Prefeitura e do IBGE e grava `site/src/lib/territorios.json`:

- o desenho dos Territórios de Gestão Compartilhada (BHMap, `TERRITORIO_GESTAO_COMPART`);
- os bairros e os moradores de cada um, pelos setores do Censo 2022 (`SETOR_CENSITARIO_2022`),
  porque "Leste 4" não diz nada a quem mora no Taquaril. A lista de todos os bairros serve à
  busca: quem chega digita o bairro, não o território;
- os indicadores dos Objetivos de Desenvolvimento Sustentável (portal de dados abertos), que a
  Prefeitura atualiza uma vez por ano;
- a renda de quem responde pela casa, setor a setor (Censo 2022), somada por território;
- as obras em execução e as paradas (BHMap, `EMPREENDIMENTOS_SUDECAP`), só a contagem e o tema.

Para mostrar outro indicador, basta acrescentar o código em `INDICADORES` e o texto em
`site/src/lib/territorio.ts`. Não é recorrente: roda à mão, em janeiro.

Uso: uv run python -m pipeline.territorios
"""

import csv
import io
import json
import re
import zipfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from connectors.http import ClienteEducado
from connectors.leis import BRASILIA
from pipeline import regioes
from pipeline.bacias import WFS, Projecao, caminho, ler_json, linhas

SAIDA = Path(__file__).resolve().parents[1] / "site/src/lib/territorios.json"
CKAN = "https://ckan.pbh.gov.br/api/3/action"
CONJUNTO = "indicadores-dos-objetivos-de-desenvolvimento-sustentavel-ods"
PAGINA = f"https://ckan.pbh.gov.br/dataset/{CONJUNTO}"
# Nome no site → código no arquivo da Prefeitura.
INDICADORES = {
    "a_pe": "O11-I19",
    "bebes": "O03-I05",
    "comercio": "O11-I20",
    "cultura": "O11-I21",
    "dengue": "O03-I12",
    "esgoto": "O06-I04",
    "favelas": "O11-I02",
    "homicidio_jovens": "O16-I02",
    "ideb": "O04-I01b",
    "matematica": "O04-I03",
    "risco": "O11-I03",
}
CENSO = "https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022"
RENDA = f"{CENSO}/Agregados_por_Setores_Censitarios_Rendimento_do_Responsavel/"
BH = "3106200"
# Situação no BHMap → nome no site. As outras (projeto, licitação, cancelada…) ficam de fora.
OBRAS = {"Em Execução de Obra": "em_obra", "Paralisado": "paradas"}
# Uma obra que atravessa territórios conta em todos onde está pelo menos esta parte do contorno.
PARTE_DA_OBRA = 0.2
# O bairro aparece na busca de um território se pelo menos esta parte dos moradores dele está lá.
PARTE_DO_BAIRRO = 0.05
TAMANHO_MAXIMO = 60 * 1024 * 1024
BAIRROS_NO_NOME = 3
REGIONAIS = {
    "B": "Barreiro", "CS": "Centro-Sul", "HC": "Hipercentro", "L": "Leste", "N": "Norte",
    "NE": "Nordeste", "NO": "Noroeste", "O": "Oeste", "P": "Pampulha", "VN": "Venda Nova",
}  # fmt: skip


class DadosMudaram(Exception):
    """A Prefeitura respondeu, mas sem os territórios ou o indicador de sempre."""


def nome(codigo: str) -> str:
    """ "NE5" → "Nordeste 5"; o Hipercentro é um só."""
    regional = REGIONAIS[codigo.rstrip("0123456789")]
    return regional if regional == "Hipercentro" else f"{regional} {codigo[-1]}"


def numero(texto: Any) -> float | None:
    try:
        return round(float(str(texto).replace(",", ".")), 2)
    except ValueError:
        return None


def bairros(setores: list[dict[str, Any]]) -> dict[str, Counter]:
    """Território → moradores por bairro, somando os setores do Censo."""
    saida: dict[str, Counter] = defaultdict(Counter)
    for f in setores:
        p = f["properties"]
        gente = p["QT_TOT_PESSOAS_RES_DOMC"] or 0
        saida[p["TGC_CONSIDERADA_SETOR"]][p["BAIRRO_CONSIDERADO_SETOR"]] += gente
    return saida


def onde_fica(gente: dict[str, Counter]) -> dict[str, list[str]]:
    """Bairro → territórios, do que tem mais moradores dele para o que tem menos."""
    por_bairro: dict[str, Counter] = defaultdict(Counter)
    for territorio, contagem in gente.items():
        for bairro, n in contagem.items():
            if bairro and n:
                por_bairro[bairro][territorio] += n
    return {
        b: [t for t, n in c.most_common() if n >= PARTE_DO_BAIRRO * c.total()]
        for b, c in sorted(por_bairro.items())
    }


def renda(
    setores: list[dict[str, Any]], valores: list[dict[str, str]], cidade: float
) -> dict[str, Any]:
    """Renda média de quem responde pela casa, com cada setor pesando pelas casas que tem.

    O IBGE esconde (X) o setor com pouca gente. A média da cidade é a oficial, não a desta conta.
    """
    territorio = {
        f["properties"]["COD_SETOR"]: f["properties"]["TGC_CONSIDERADA_SETOR"] for f in setores
    }
    soma: dict[str, float] = defaultdict(float)
    casas: dict[str, float] = defaultdict(float)
    for v in valores:
        media, n = numero(v["V06004"]), numero(v["V06001"])
        if media is None or not n or v["CD_SETOR"] not in territorio:
            continue
        soma[territorio[v["CD_SETOR"]]] += media * n
        casas[territorio[v["CD_SETOR"]]] += n
    if len(soma) < 40:
        raise DadosMudaram(f"renda em só {len(soma)} territórios")
    conta = sum(soma.values()) / sum(casas.values())
    if abs(conta - cidade) > 0.05 * cidade:
        raise DadosMudaram(f"a renda somada ({conta:.0f}) não fecha com a da cidade ({cidade:.0f})")
    return {
        "anos": [2022],
        "bh": [round(cidade)],
        "territorios": {t: [round(soma[t] / casas[t])] for t in sorted(soma)},
    }


def dentro(x: float, y: float, geometria: dict[str, Any]) -> bool:
    """Se o ponto está na área: dentro de um número ímpar de anéis, porque o buraco também é um."""
    return sum(regioes.dentro((x, y), anel) for anel in linhas(geometria)) % 2 == 1


def obras(desenho: list[dict[str, Any]], empreendimentos: list[dict[str, Any]]) -> dict[str, Any]:
    """Por território, os temas das obras em execução e das paradas. A lista vazia é zero obra."""
    areas = [(f["properties"]["IDENT_TERRITORIO_GEST_COMPART"], f["geometry"]) for f in desenho]
    por: dict[str, dict[str, list[str]]] = {
        codigo: {tipo: [] for tipo in OBRAS.values()} for codigo, _ in areas
    }
    cidade = dict.fromkeys(OBRAS.values(), 0)
    for f in empreendimentos:
        tipo = OBRAS.get(f["properties"]["STATUS"])
        if not tipo or not f["geometry"]:
            continue
        cidade[tipo] += 1
        contorno = [p for anel in linhas(f["geometry"]) for p in anel]
        # Uns 25 pontos bastam para saber onde a obra está; há contornos com milhares.
        pontos = contorno[:: max(1, len(contorno) // 25)]
        achados = Counter(
            next((c for c, area in areas if dentro(p[0], p[1], area)), None) for p in pontos
        )
        for codigo, n in achados.items():
            if codigo and n >= PARTE_DA_OBRA * len(pontos):
                por[codigo][tipo].append(f["properties"]["TEMATICA"] or "Outros")
    if not cidade["em_obra"]:
        raise DadosMudaram("nenhuma obra em execução: a situação mudou de nome?")
    for tipos in por.values():
        for temas in tipos.values():
            temas.sort()
    return {"bh": cidade, "territorios": dict(sorted(por.items()))}


def serie(registros: list[dict[str, Any]]) -> dict[str, Any]:
    """Um indicador: os anos, a linha da cidade e a de cada território (None onde não há)."""
    cidade: dict[int, float | None] = {}
    por_territorio: dict[str, dict[int, float | None]] = defaultdict(dict)
    for r in registros:
        ano, valor = int(r["ANO"]), numero(r["VALOR"])
        if r["TIPO_DESAGREGA"] == "MUNICÍPIO":
            cidade[ano] = valor
        elif r["TIPO_DESAGREGA"] == "TERRITORIAL - TGC":
            por_territorio[r["CATEGORIA"]][ano] = valor
    if not cidade or len(por_territorio) < 40:
        raise DadosMudaram(f"{len(cidade)} anos da cidade e {len(por_territorio)} territórios")
    anos = sorted({ano for t in por_territorio.values() for ano in t})
    return {
        "anos": anos,
        "bh": [cidade.get(a) for a in anos],
        "territorios": {t: [v.get(a) for a in anos] for t, v in sorted(por_territorio.items())},
    }


def montar(
    desenho: dict[str, Any],
    setores: dict[str, Any],
    series: dict[str, dict[str, Any]],
    as_obras: dict[str, Any],
    atualizado: str,
    quando: str,
) -> dict[str, Any]:
    proj = Projecao(desenho["features"])
    gente = bairros(setores["features"])
    territorios = []
    for f in desenho["features"]:
        codigo = f["properties"]["IDENT_TERRITORIO_GEST_COMPART"]
        territorios.append(
            {
                "id": codigo,
                "nome": nome(codigo),
                "bairros": [b for b, _ in gente[codigo].most_common(BAIRROS_NO_NOME)],
                "moradores": sum(gente[codigo].values()),
                "d": caminho(linhas(f["geometry"]), proj, fechar=True),
            }
        )
    return {
        "url": PAGINA,
        "atualizado": atualizado,
        "extraido_em": quando,
        "largura": proj.largura,
        "altura": proj.altura,
        "territorios": sorted(territorios, key=lambda t: t["nome"]),
        "bairros": onde_fica(gente),
        "indicadores": series,
        "obras": as_obras,
    }


def recurso_mais_novo(cliente: ClienteEducado) -> dict[str, Any]:
    pacote = json.loads(cliente.obter(f"{CKAN}/package_show?id={CONJUNTO}"))["result"]
    dados = [
        r
        for r in pacote["resources"]
        if r.get("datastore_active") and "Indicadores ODS" in r["name"]
    ]
    if not dados:
        raise DadosMudaram("nenhum arquivo de indicadores no portal")
    return max(dados, key=lambda r: r.get("last_modified") or r["created"])


def baixar_indicador(cliente: ClienteEducado, recurso: str, codigo: str) -> list[dict[str, Any]]:
    filtro = f"%7B%22CODIND%22:%22{codigo}%22%7D"
    url = f"{CKAN}/datastore_search?resource_id={recurso}&limit=10000&filters={filtro}"
    return json.loads(cliente.obter(url, maximo=TAMANHO_MAXIMO))["result"]["records"]


def camada(cliente: ClienteEducado, nome_: str, campos: str = "") -> dict[str, Any]:
    url = WFS.format(nome_) + (f"&propertyName={campos}" if campos else "")
    return ler_json(cliente.obter(url, maximo=TAMANHO_MAXIMO))


def baixar_renda(cliente: ClienteEducado, recorte: str) -> list[dict[str, str]]:
    """As linhas de BH na tabela de renda mais nova: "setores" ou "municipios"."""
    pagina = cliente.obter(RENDA).decode("latin-1")
    nomes = re.findall(rf"Agregados_por_{recorte}_renda_responsavel_BR_\d+_csv\.zip", pagina)
    if not nomes:
        raise DadosMudaram(f"o IBGE mudou o nome do arquivo de renda por {recorte}")
    with zipfile.ZipFile(io.BytesIO(cliente.obter(RENDA + max(nomes), maximo=TAMANHO_MAXIMO))) as z:
        texto = z.read(z.namelist()[0]).decode("latin-1")
    linhas_ = csv.DictReader(io.StringIO(texto), delimiter=";")
    return [v for v in linhas_ if next(iter(v.values())).startswith(BH)]


def main() -> None:
    cliente = ClienteEducado()
    recurso = recurso_mais_novo(cliente)
    series = {
        n: serie(baixar_indicador(cliente, recurso["id"], codigo))
        for n, codigo in INDICADORES.items()
    }
    desenho = camada(cliente, "TERRITORIO_GESTAO_COMPART")
    setores = camada(
        cliente,
        "SETOR_CENSITARIO_2022",
        "COD_SETOR,TGC_CONSIDERADA_SETOR,BAIRRO_CONSIDERADO_SETOR,QT_TOT_PESSOAS_RES_DOMC",
    )
    cidade = numero(baixar_renda(cliente, "municipios")[0]["V06004"])
    series["renda"] = renda(setores["features"], baixar_renda(cliente, "setores"), cidade or 0)
    dados = montar(
        desenho,
        setores,
        series,
        obras(desenho["features"], camada(cliente, "EMPREENDIMENTOS_SUDECAP")["features"]),
        (recurso.get("last_modified") or recurso["created"])[:10],
        datetime.now(BRASILIA).date().isoformat(),
    )
    texto = json.dumps(dados, ensure_ascii=False, separators=(",", ":"))
    SAIDA.write_text(texto + "\n", "utf-8", newline="\n")
    print(f"{len(dados['territorios'])} territórios, {SAIDA.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
