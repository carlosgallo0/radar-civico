"""As bacias, os rios, as nascentes e as estações de BH, para os mapas do painel.

Lê as camadas do WFS aberto da Prefeitura (BHMap, IDE-BHGEO): `ISA_BACIA` (o desenho
das 98 bacias), `CURSO_DAGUA` (os rios, com o tipo de canal),
`LIMITE_MUNICIPIO`, `AREA_RISCO_INUNDACAO`, `NASCENTE`, `INDICE_QUALIDADE_NASCENTES` e
`LAGOA_PAMPULHA`. Junta os índices de cada bacia (`docs/isa_bacias_2024.csv`, do Plano Municipal
de Saneamento) e as estações de `docs/estacoes_agua.yaml`, simplifica os desenhos,
projeta para o SVG e grava
`site/src/lib/bacias.json`; os rios com nome, um a um, vão para `site/src/lib/rios.json`.

Não é recorrente: o índice muda a cada plano (de quatro em quatro anos) e o cadastro dos rios,
devagar. Roda à mão quando a Prefeitura publicar um plano novo ou quando a lista de estações
mudar (docs/ideias/hidrografia.md e ADR 0019).

Uso: uv run python -m pipeline.bacias
"""

import csv
import json
import math
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from connectors.http import ClienteEducado
from connectors.leis import BRASILIA
from pipeline.epicos import normalizar

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "site/src/lib/bacias.json"
SAIDA_RIOS = RAIZ / "site/src/lib/rios.json"
ESTACOES = RAIZ / "docs/estacoes_agua.yaml"
# A camada ISA_BACIA dá o desenho, mas os números dela são os do Plano de 2020 (a interceptação
# soma 0,897; a população, 2,5 milhões). Os de agora vêm da tabela 4.2 do Plano 2024-2027, com o
# Censo de 2022, transcrita em `docs/isa_bacias_2024.csv`. Saiu um Plano novo: trocar os dois.
INDICES = RAIZ / "docs/isa_bacias_2024.csv"
PLANO = {
    "nome": "Plano Municipal de Saneamento 2024-2027",
    "url": (
        "https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/"
        "obras-e-infraestrutura/volumei_textos-pms2024_2027.pdf"
    ),
    "ano": 2024,
    # Texto do Plano, seção 5.1: moradores dentro das manchas de inundação.
    "na_mancha": 51534,
}
WFS = (
    "https://bhmap.pbh.gov.br/v2/api/idebhgeo/wfs?service=WFS&version=2.0.0&request=GetFeature"
    "&outputFormat=application/json&typeNames=ide_bhgeo:{}"
)
# Largura do desenho, em unidades do SVG. As coordenadas vêm em metros (UTM 23S, EPSG:31983).
LARGURA = 300
# Quanto um traço pode se afastar do original ao simplificar, em unidades do SVG.
TOLERANCIA = 0.5

# O tipo de canal da Prefeitura, em quatro grupos que o leitor entende.
CANAIS = {
    "CANAL REVESTIDO FECHADO": "fechado",
    "CANAL REVESTIDO ABERTO": "aberto",
    "LEITO ALTERADO": "aberto",
    "LEITO NATURAL": "natural",
    "LEITO SEMINATURAL": "natural",
}
# Os dois ribeirões que levam às grandes estações, como aparecem no cadastro.
PRINCIPAIS = {"DOS ARRUDAS": "Ribeirão Arrudas", "DA ONCA": "Ribeirão do Onça"}
NOTAS = {"OTIMA": "otima", "BOA": "boa", "ABAIXO DO ESPERADO": "abaixo"}
CAMADAS = {
    "isa": "ISA_BACIA",
    "rios": "CURSO_DAGUA",
    "limite": "LIMITE_MUNICIPIO",
    "inundacao": "AREA_RISCO_INUNDACAO",
    "nascentes": "NASCENTE",
    "notas": "INDICE_QUALIDADE_NASCENTES",
    "lagoa": "LAGOA_PAMPULHA",
}
TIPOS_DE_ESTACAO = {"grande", "pequena", "fluvial"}
# No cadastro, os nomes vêm sem acento e às vezes não são nome: "DA RUA MAGI SALOMON", "DN 800".
_SEM_NOME = re.compile(r"^(-|SE[MN] NOME|DRENAGEM|DN |ESCADA|AFLUENTE|DA (RUA|R\.|AV)|\d)|\(")
_ARTIGO = re.compile(r"^(?:CORREGO )?(D[AEO]S?) ")
ACENTOS = {
    "ACUDINHO": "Açudinho", "AGUA": "Água", "ANTONIO": "Antônio", "BARAUNA": "Baraúna",
    "BETANIA": "Betânia", "BICAO": "Bicão", "CANDELARIA": "Candelária", "CAPAO": "Capão",
    "CHACARA": "Chácara", "D'AGUA": "d'Água", "EFIGENIA": "Efigênia", "EMBAUBAS": "Embaúbas",
    "GLORIA": "Glória", "INES": "Inês", "JATOBA": "Jatobá", "JOAO": "João", "JOSE": "José",
    "LEITAO": "Leitão", "MERGULHAO": "Mergulhão", "MINEIRAO": "Mineirão", "ONCA": "Onça",
    "PAIXAO": "Paixão", "PETUNIAS": "Petúnias", "RENASCENCA": "Renascença",
    "RIBEIRAO": "Ribeirão", "SANATORIO": "Sanatório", "SAO": "São", "TUNEL": "Túnel",
    "ZOOLOGICO": "Zoológico",
    "AABB": "AABB", "VI": "VI", "CAFUNDO": "Cafundó", "BRAUNA": "Braúna", "JOOES": "Joões",
}  # fmt: skip


def ler_json(corpo: bytes) -> dict[str, Any]:
    """O WFS manda umas camadas em UTF-8 e outras em Latin-1."""
    try:
        texto = corpo.decode("utf-8")
    except UnicodeDecodeError:
        texto = corpo.decode("latin-1")
    return json.loads(texto)


def simplificar(pontos: list[tuple[float, float]], tolerancia: float) -> list[tuple[float, float]]:
    """Douglas-Peucker: tira os pontos que quase não mudam o traço."""
    if len(pontos) < 3:
        return pontos
    (ax, ay), (bx, by) = pontos[0], pontos[-1]
    dx, dy = bx - ax, by - ay
    base = math.hypot(dx, dy)
    maior, onde = -1.0, 0
    for i, (px, py) in enumerate(pontos[1:-1], start=1):
        if base:
            d = abs(dy * px - dx * py + bx * ay - by * ax) / base
        else:
            d = math.hypot(px - ax, py - ay)
        if d > maior:
            maior, onde = d, i
    if maior <= tolerancia:
        return [pontos[0], pontos[-1]]
    return simplificar(pontos[: onde + 1], tolerancia)[:-1] + simplificar(pontos[onde:], tolerancia)


def linhas(geometria: dict[str, Any]) -> list[list[tuple[float, float]]]:
    """Os anéis de um polígono ou os traços de uma linha, qualquer que seja o tipo."""
    tipo, c = geometria["type"], geometria["coordinates"]
    if tipo == "LineString":
        partes = [c]
    elif tipo in ("MultiLineString", "Polygon"):
        partes = c
    elif tipo == "MultiPolygon":
        partes = [anel for poligono in c for anel in poligono]
    else:
        return []
    return [[(float(p[0]), float(p[1])) for p in parte] for parte in partes]


class Projecao:
    """Metros para o SVG: x cresce para a direita e y para baixo, com o norte em cima."""

    def __init__(self, features: list[dict[str, Any]], largura: float = LARGURA):
        xs, ys = [], []
        for f in features:
            for linha in linhas(f["geometry"]):
                xs += [p[0] for p in linha]
                ys += [p[1] for p in linha]
        self.x0, self.y1 = min(xs), max(ys)
        self.escala = largura / (max(xs) - self.x0)
        self.largura = largura
        self.altura = math.ceil((self.y1 - min(ys)) * self.escala)

    def __call__(self, p: tuple[float, float]) -> tuple[float, float]:
        return ((p[0] - self.x0) * self.escala, (self.y1 - p[1]) * self.escala)


def _num(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def caminho(partes: list[list[tuple[float, float]]], proj: Projecao, fechar: bool) -> str:
    """Um atributo `d` de SVG, com os traços simplificados e sem os pontos que somem."""
    pedacos = []
    for parte in partes:
        pontos = simplificar([proj(p) for p in parte], TOLERANCIA)
        # Arredondados, pontos vizinhos viram o mesmo: fica um só.
        texto: list[str] = []
        for x, y in pontos:
            par = f"{_num(x)} {_num(y)}"
            if not texto or texto[-1] != par:
                texto.append(par)
        if len(texto) < (3 if fechar else 2):
            continue
        pedacos.append("M" + " ".join(texto) + ("Z" if fechar else ""))
    return "".join(pedacos)


def comprimento(partes: list[list[tuple[float, float]]]) -> float:
    """Em metros, pelas coordenadas originais."""
    return sum(math.dist(a, b) for parte in partes for a, b in zip(parte, parte[1:], strict=False))


def area(features: list[dict[str, Any]]) -> float:
    """Em km², descontados os buracos dos polígonos."""

    def anel(pontos: list[list[float]]) -> float:
        pares = zip(pontos, pontos[1:] + pontos[:1], strict=True)
        return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in pares)) / 2

    total = 0.0
    for f in features:
        c = f["geometry"]["coordinates"]
        for poligono in c if f["geometry"]["type"] == "MultiPolygon" else [c]:
            total += anel(poligono[0]) - sum(anel(buraco) for buraco in poligono[1:])
    return total / 1e6


def ler_estacoes(caminho: Path = ESTACOES) -> dict[str, Any]:
    """A lista feita à mão, conferida: nenhum número sem data e sem link."""
    lido = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    vistos: set[str] = set()
    for e in lido["estacoes"]:
        faltam = [c for c in ("id", "nome", "utm", "diz", "quando", "fonte", "url") if not e.get(c)]
        if faltam or e["id"] in vistos or e.get("tipo") not in TIPOS_DE_ESTACAO:
            raise ValueError(f"estação {e.get('id')}: faltam {faltam}, repetida ou tipo errado")
        vistos.add(e["id"])
    if sum(a["parte"] for a in lido["agua"]) != 100:
        raise ValueError("as partes da água não somam 100")
    if not all(e["url"].startswith("https://") for e in [*lido["estacoes"], lido["agua_fonte"]]):
        raise ValueError("link sem https")
    return lido


def estacoes_no_mapa(lido: dict[str, Any], proj: Projecao) -> dict[str, Any]:
    lista = []
    for e in lido["estacoes"]:
        x, y = proj(tuple(e["utm"]))
        resto = {c: v for c, v in e.items() if c != "utm"}
        lista.append({**resto, "x": round(x, 1), "y": round(y, 1)})
    return {"estacoes": lista, "agua": lido["agua"], "agua_fonte": lido["agua_fonte"]}


def nascentes_no_mapa(
    nascentes: list[dict[str, Any]], notas: list[dict[str, Any]], proj: Projecao
) -> dict[str, Any]:
    """Um ponto por nascente, agrupado pela nota. Cada ponto é um traço de tamanho zero."""
    nota = {
        f["properties"]["ID_NASC"]: NOTAS.get(f["properties"]["AVALIACAO_QUALIDADE"] or "")
        for f in notas
    }
    grupos: dict[str, list[str]] = {g: [] for g in ("otima", "boa", "abaixo", "sem_nota")}
    for f in nascentes:
        x, y = proj(tuple(f["geometry"]["coordinates"][:2]))
        grupo = nota.get(f["properties"]["ID_NASCENTE"]) or "sem_nota"
        grupos[grupo].append(f"M{_num(x)} {_num(y)}h0")
    return {
        "total": len(nascentes),
        "grupos": [
            {"nota": g, "quantas": len(pontos), "d": "".join(pontos)}
            for g, pontos in grupos.items()
        ],
    }


def _bonito(nome: str) -> str:
    """ "CAPAO DA POSSE" → "Capão da Posse"."""
    miudas = {"DA", "DE", "DO", "DAS", "DOS"}
    return " ".join(
        p.lower() if p in miudas else ACENTOS.get(p, p.capitalize()) for p in nome.split()
    )


def _onde_escrever(partes: list[list[tuple[float, float]]], proj: Projecao) -> dict[str, float]:
    """O ponto do desenho mais perto do meio dele: ali vai o número do rio."""
    pontos = [proj(p) for parte in partes for p in parte]
    mx = sum(p[0] for p in pontos) / len(pontos)
    my = sum(p[1] for p in pontos) / len(pontos)
    x, y = min(pontos, key=lambda p: math.hypot(p[0] - mx, p[1] - my))
    return {"x": round(x, 1), "y": round(y, 1)}


def rios_com_nome(
    rios: dict[str, Any], lagoa: dict[str, Any], proj: Projecao
) -> list[dict[str, Any]]:
    """Um traço por rio com nome, para acender no mapa os que as notícias citam.

    O cadastro parte o rio em trechos e varia o nome: "SARANDI" e "SARANDI OU DO CABRAL" são o
    mesmo. Trechos que dividem um nome viram um rio só.
    """
    grupos: list[dict[str, Any]] = []
    for f in rios["features"]:
        bruto = (f["properties"].get("NOME") or "-").strip().upper()
        bruto = bruto.replace("Á", "A").replace("DAGUA", "D'AGUA")
        if _SEM_NOME.search(bruto):
            continue
        partes = [p.strip() for p in bruto.split(" OU ")]
        artigos = {_ARTIGO.sub("", p): (_ARTIGO.match(p) or ["", ""])[1] for p in partes}
        meus = [g for g in grupos if g["artigos"].keys() & artigos.keys()]
        grupo = {"artigos": {}, "sozinhos": [], "classes": Counter(), "trechos": []}
        for g in meus:
            grupos.remove(g)
            grupo["artigos"] |= g["artigos"]
            grupo["sozinhos"] += g["sozinhos"]
            grupo["classes"] += g["classes"]
            grupo["trechos"] += g["trechos"]
        for nome, artigo in artigos.items():
            grupo["artigos"][nome] = grupo["artigos"].get(nome) or artigo
        if len(partes) == 1:
            grupo["sozinhos"] += artigos
        tracos = linhas(f["geometry"])
        classe = str(f["properties"].get("CLASSIF_HIDROLOGICA") or "")
        tipo = {"RIO": "Rio", "RIBEIRAO": "Ribeirão"}.get(classe, "Córrego")
        grupo["classes"][tipo] += comprimento(tracos)
        grupo["trechos"] += tracos
        grupos.append(grupo)
    prontos = []
    for g in grupos:
        nome = (g["sozinhos"] or list(g["artigos"]))[0]
        artigo = {"ARRUDAS": "", "ONCA": "DO"}.get(nome, g["artigos"][nome])
        tipo = g["classes"].most_common(1)[0][0]
        d = caminho(g["trechos"], proj, fechar=False)
        if d:
            prontos.append(
                {
                    "id": normalizar(nome).replace(" ", "-"),
                    "nome": f"{tipo} {_bonito(f'{artigo} {nome}')}",
                    "nomes": sorted({normalizar(n) for n in g["artigos"]}),
                    **_onde_escrever(g["trechos"], proj),
                    "d": d,
                }
            )
    agua = [linha for f in lagoa["features"] for linha in linhas(f["geometry"])]
    prontos.append(
        {
            "id": "lagoa-da-pampulha",
            "nome": "Lagoa da Pampulha",
            "nomes": [],
            **_onde_escrever(agua, proj),
            "d": caminho(agua, proj, fechar=True),
            "lagoa": True,
        }
    )
    return sorted(prontos, key=lambda r: r["id"])


def ler_indices(caminho_csv: Path = INDICES) -> dict[int, dict[str, float]]:
    """Os índices do Plano, por código da bacia."""
    with caminho_csv.open(encoding="utf-8", newline="") as arquivo:
        return {
            int(linha["codigo"]): {
                c: float(linha[c]) for c in ("populacao", "coleta", "interceptacao", "isa")
            }
            for linha in csv.DictReader(arquivo)
        }


def montar(
    camadas: dict[str, dict[str, Any]],
    estacoes: dict[str, Any],
    indices: dict[int, dict[str, float]],
    quando: str,
) -> dict[str, Any]:
    isa, rios, limite = camadas["isa"], camadas["rios"], camadas["limite"]
    proj = Projecao(isa["features"])
    bacias = []
    for f in isa["features"]:
        p = f["properties"]
        indice = indices[int(p["COD_BACIA"])]
        pop = int(indice["populacao"])
        bacias.append(
            {
                "nome": " ".join((p.get("NOME_BACIA") or "Sem nome").split()),
                "populacao": pop,
                "sem_rede": round(pop * (1 - indice["coleta"])),
                # Inclui quem não tem rede: sem rede, o esgoto também não chega à estação.
                "fora_da_estacao": round(pop * (1 - indice["interceptacao"])),
                "isa": indice["isa"],
                "d": caminho(linhas(f["geometry"]), proj, fechar=True),
            }
        )
    bacias.sort(key=lambda b: b["nome"])

    tracos: dict[str, list[str]] = {}
    metros: dict[str, float] = {}
    principais: dict[str, list[str]] = {}
    for f in rios["features"]:
        grupo = CANAIS.get(f["properties"].get("TIPO_CANAL") or "", "sem_cadastro")
        partes = linhas(f["geometry"])
        metros[grupo] = metros.get(grupo, 0.0) + comprimento(partes)
        d = caminho(partes, proj, fechar=False)
        if d:
            tracos.setdefault(grupo, []).append(d)
            if nome := PRINCIPAIS.get((f["properties"].get("NOME") or "").strip()):
                principais.setdefault(nome, []).append(d)

    ordem = ["natural", "aberto", "fechado", "sem_cadastro"]
    return {
        "fonte": "BHMap (IDE-BHGEO, Prefeitura de Belo Horizonte)",
        "url": "https://bhmap.pbh.gov.br/",
        "extraido_em": quando,
        "plano": PLANO,
        "largura": proj.largura,
        "altura": proj.altura,
        "area_km2": round(area(limite["features"]), 1),
        "divisa": "".join(
            caminho(linhas(f["geometry"]), proj, fechar=True) for f in limite["features"]
        ),
        "bacias": bacias,
        "rios": [
            {"canal": g, "km": round(metros.get(g, 0.0) / 1000, 1), "d": "".join(tracos.get(g, []))}
            for g in ordem
        ],
        "principais": [{"nome": n, "d": "".join(ds)} for n, ds in sorted(principais.items())],
        "inundacao": {
            "km2": round(area(camadas["inundacao"]["features"]), 1),
            "d": "".join(
                caminho(linhas(f["geometry"]), proj, fechar=True)
                for f in camadas["inundacao"]["features"]
            ),
        },
        "nascentes": nascentes_no_mapa(
            camadas["nascentes"]["features"], camadas["notas"]["features"], proj
        ),
        **estacoes_no_mapa(estacoes, proj),
    }


def baixar(cliente: ClienteEducado, camada: str) -> dict[str, Any]:
    return ler_json(cliente.obter(WFS.format(camada)))


def main() -> None:
    cliente = ClienteEducado()
    camadas = {nome: baixar(cliente, camada) for nome, camada in CAMADAS.items()}
    dados = montar(
        camadas,
        ler_estacoes(),
        ler_indices(),
        datetime.now(BRASILIA).date().isoformat(),
    )
    SAIDA.write_text(json.dumps(dados, ensure_ascii=False, separators=(",", ":")), "utf-8")
    # A mesma projeção das bacias: os rios acesos caem em cima dos outros mapas.
    nomeados = rios_com_nome(
        camadas["rios"], camadas["lagoa"], Projecao(camadas["isa"]["features"])
    )
    SAIDA_RIOS.write_text(
        json.dumps({"rios": nomeados}, ensure_ascii=False, indent=0) + "\n", "utf-8", newline="\n"
    )
    print(f"{len(nomeados)} rios com nome: {', '.join(r['nome'] for r in nomeados)}")
    pop = sum(b["populacao"] for b in dados["bacias"])
    fora = sum(b["fora_da_estacao"] for b in dados["bacias"])
    km = {r["canal"]: r["km"] for r in dados["rios"]}
    print(f"{len(dados['bacias'])} bacias, {pop} pessoas, {fora} com esgoto fora da estação")
    print(f"nascentes: {[(g['nota'], g['quantas']) for g in dados['nascentes']['grupos']]}")
    print(f"inundação: {dados['inundacao']['km2']} de {dados['area_km2']} km²")
    print(f"principais: {[(p['nome'], len(p['d'])) for p in dados['principais']]}")
    print(f"rios: {km}; {SAIDA.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
