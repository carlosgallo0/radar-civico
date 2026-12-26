"""As bacias e os rios de BH, do mapa aberto da Prefeitura (BHMap), para os mapas do painel.

Lê duas camadas do WFS da IDE-BHGEO: `ISA_BACIA` (o Índice de Salubridade Ambiental das 98
bacias, do Plano Municipal de Saneamento) e `CURSO_DAGUA` (os rios e córregos, com o tipo de
canal). Simplifica os desenhos, projeta para o SVG e grava `site/src/lib/bacias.json`.

Não é recorrente: o índice muda a cada plano (de quatro em quatro anos) e o cadastro dos rios,
devagar. Roda à mão quando a Prefeitura publicar um plano novo (docs/ideias/hidrografia.md e
ADR 0019).

Uso: uv run python -m pipeline.bacias
"""

import json
import math
from datetime import datetime
from pathlib import Path
from typing import Any

from connectors.http import ClienteEducado
from connectors.leis import BRASILIA

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "site/src/lib/bacias.json"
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


def montar(isa: dict[str, Any], rios: dict[str, Any], quando: str) -> dict[str, Any]:
    proj = Projecao(isa["features"])
    bacias = []
    for f in isa["features"]:
        p = f["properties"]
        bacias.append(
            {
                "nome": " ".join((p.get("NOME_BACIA") or "Sem nome").split()),
                "populacao": int(p["POPULACAO_BACIA"]),
                "sem_rede": int(p["POPULACAO_SEM_REDE_COLETORA"]),
                # Inclui quem não tem rede: sem rede, o esgoto também não chega à estação.
                "fora_da_estacao": int(p["POPULACAO_SEM_INTERCEPTACAO"]),
                "isa": round(float(p["ISA"]), 3),
                "d": caminho(linhas(f["geometry"]), proj, fechar=True),
            }
        )
    bacias.sort(key=lambda b: b["nome"])

    tracos: dict[str, list[str]] = {}
    metros: dict[str, float] = {}
    for f in rios["features"]:
        grupo = CANAIS.get(f["properties"].get("TIPO_CANAL") or "", "sem_cadastro")
        partes = linhas(f["geometry"])
        metros[grupo] = metros.get(grupo, 0.0) + comprimento(partes)
        d = caminho(partes, proj, fechar=False)
        if d:
            tracos.setdefault(grupo, []).append(d)

    ordem = ["natural", "aberto", "fechado", "sem_cadastro"]
    return {
        "fonte": "BHMap (IDE-BHGEO, Prefeitura de Belo Horizonte)",
        "url": "https://bhmap.pbh.gov.br/",
        "extraido_em": quando,
        "largura": proj.largura,
        "altura": proj.altura,
        "bacias": bacias,
        "rios": [
            {"canal": g, "km": round(metros.get(g, 0.0) / 1000, 1), "d": "".join(tracos.get(g, []))}
            for g in ordem
        ],
    }


def baixar(cliente: ClienteEducado, camada: str) -> dict[str, Any]:
    return ler_json(cliente.obter(WFS.format(camada)))


def main() -> None:
    cliente = ClienteEducado()
    dados = montar(
        baixar(cliente, "ISA_BACIA"),
        baixar(cliente, "CURSO_DAGUA"),
        datetime.now(BRASILIA).date().isoformat(),
    )
    SAIDA.write_text(json.dumps(dados, ensure_ascii=False, separators=(",", ":")), "utf-8")
    pop = sum(b["populacao"] for b in dados["bacias"])
    fora = sum(b["fora_da_estacao"] for b in dados["bacias"])
    km = {r["canal"]: r["km"] for r in dados["rios"]}
    print(f"{len(dados['bacias'])} bacias, {pop} pessoas, {fora} com esgoto fora da estação")
    print(f"rios: {km}; {SAIDA.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
