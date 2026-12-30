"""Os 40 territórios de BH e os indicadores que a Prefeitura publica para cada um.

Junta três fontes abertas da Prefeitura e grava `site/src/lib/territorios.json`:

- o desenho dos Territórios de Gestão Compartilhada (BHMap, `TERRITORIO_GESTAO_COMPART`);
- os bairros e os moradores de cada um, pelos setores do Censo 2022 (`SETOR_CENSITARIO_2022`),
  porque "Leste 4" não diz nada a quem mora no Taquaril;
- os indicadores dos Objetivos de Desenvolvimento Sustentável (portal de dados abertos), que a
  Prefeitura atualiza uma vez por ano.

É a base do "Meu território" (docs/ideias/visualizacoes-adicionais.md). Para mostrar outro
indicador, basta acrescentar o código em `INDICADORES`. Não é recorrente: roda à mão, em janeiro.

Uso: uv run python -m pipeline.territorios
"""

import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from connectors.http import ClienteEducado
from connectors.leis import BRASILIA
from pipeline.bacias import WFS, Projecao, caminho, ler_json, linhas

SAIDA = Path(__file__).resolve().parents[1] / "site/src/lib/territorios.json"
CKAN = "https://ckan.pbh.gov.br/api/3/action"
CONJUNTO = "indicadores-dos-objetivos-de-desenvolvimento-sustentavel-ods"
PAGINA = f"https://ckan.pbh.gov.br/dataset/{CONJUNTO}"
# Nome no site → código no arquivo da Prefeitura.
INDICADORES = {"bebes": "O03-I05"}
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
        "indicadores": series,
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


def main() -> None:
    cliente = ClienteEducado()
    recurso = recurso_mais_novo(cliente)
    series = {
        n: serie(baixar_indicador(cliente, recurso["id"], codigo))
        for n, codigo in INDICADORES.items()
    }
    campos = "TGC_CONSIDERADA_SETOR,BAIRRO_CONSIDERADO_SETOR,QT_TOT_PESSOAS_RES_DOMC"
    dados = montar(
        ler_json(cliente.obter(WFS.format("TERRITORIO_GESTAO_COMPART"), maximo=TAMANHO_MAXIMO)),
        ler_json(
            cliente.obter(
                WFS.format("SETOR_CENSITARIO_2022") + f"&propertyName={campos}",
                maximo=TAMANHO_MAXIMO,
            )
        ),
        series,
        (recurso.get("last_modified") or recurso["created"])[:10],
        datetime.now(BRASILIA).date().isoformat(),
    )
    texto = json.dumps(dados, ensure_ascii=False, separators=(",", ":"))
    SAIDA.write_text(texto + "\n", "utf-8", newline="\n")
    print(f"{len(dados['territorios'])} territórios, {SAIDA.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
