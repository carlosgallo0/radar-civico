"""O desenho do mapa das casas: a Avenida do Contorno grande, fora de escala, e cada casa nele.

O traçado vem do BHMap (camada `LOGRADOURO`, a Avenida do Contorno), em pedaços que este módulo
emenda num anel e simplifica. A avenida ocupa o meio do quadro. As casas de dentro ficam no ponto
real, na mesma ampliação. As de fora vão para a faixa entre a avenida e a borda do quadro, na
direção certa: quanto mais longe da avenida, mais perto da borda, numa escala que comprime a
distância (Santa Tereza fica junto da avenida, a Pampulha perto da borda).

A segunda vista, `cidade`, é a BH inteira em escala: o contorno das dez regionais
(`pipeline/regioes.json`), a avenida pequena no meio e cada casa no ponto real, no mesmo quadro.
As duas vistas levam os pontos de referência (praças, metrô, avenidas, a lagoa), de
`pipeline/referencias.py`.

Grava `site/src/lib/contorno.json`. O site afasta as casas que encostam e liga cada uma ao seu
ponto por uma linha fina, na montagem, porque o tamanho de cada casa muda com a agenda
(site/src/lib/mapaCasas.ts, ADR 0021). Roda junto com `pipeline.mapa_casas`.
"""

import json
import math
from pathlib import Path
from typing import Any
from urllib.parse import quote

from connectors.http import ClienteEducado
from pipeline import referencias
from pipeline.bacias import ler_json, linhas, simplificar

SAIDA = Path(__file__).resolve().parents[1] / "site/src/lib/contorno.json"
REGIOES = Path(__file__).with_name("regioes.json")
AVENIDA = (
    "https://bhmap.pbh.gov.br/v2/api/idebhgeo/wfs?service=WFS&version=2.0.0&request=GetFeature"
    "&outputFormat=application/json&typeNames=ide_bhgeo:LOGRADOURO&CQL_FILTER="
    + quote("TIPO_LOGRADOURO='AVENIDA' AND NOME_LOGRADOURO='DO CONTORNO'")
)

# O quadro, em unidades do SVG, e a faixa de cada lado para as casas de fora do Contorno.
LARGURA = 560
ALTURA = 460
FAIXA = 82
# Distância mínima entre a casa de fora e a borda do quadro, e entre ela e a avenida.
RESPIRO = 12
# Em quantos metros além da avenida a casa chega a uns dois terços do caminho até a borda.
DISTANCIA = 2500
# Quanto o traço simplificado pode se afastar do original, em unidades do SVG.
TOLERANCIA = 1.2
# Abaixo desta abertura, em graus, o vértice é um bico do cadastro, não uma curva da avenida.
ANGULO = 45

Ponto = tuple[float, float]


def _emendar(a: list[Ponto], b: list[Ponto]) -> tuple[float, list[Ponto]]:
    """A melhor emenda de dois pedaços, virando um ou outro: a distância das pontas e o traço."""
    jeitos = [(a, b), (a, b[::-1]), (a[::-1], b), (b, a)]
    um, outro = min(jeitos, key=lambda j: math.dist(j[0][-1], j[1][0]))
    distancia = math.dist(um[-1], outro[0])
    return distancia, um + (outro[1:] if distancia < 1 else outro)


def encadear(partes: list[list[Ponto]]) -> list[Ponto]:
    """Emenda os pedaços da avenida num anel, sempre pelo par de pontas mais perto de todos.

    Assim as pontas que se tocam se juntam primeiro, e os buracos do cadastro (a avenida passa
    por baixo de um viaduto, muda de nome num trecho) ficam para o fim, cada um no seu lugar.
    """
    cadeias = [list(p) for p in partes if len(p) >= 2]
    while len(cadeias) > 1:
        melhor: tuple[float, int, int, list[Ponto]] | None = None
        for i in range(len(cadeias)):
            for j in range(i + 1, len(cadeias)):
                distancia, juntas = _emendar(cadeias[i], cadeias[j])
                if melhor is None or distancia < melhor[0]:
                    melhor = (distancia, i, j, juntas)
        assert melhor
        _, i, j, juntas = melhor
        cadeias = [c for k, c in enumerate(cadeias) if k not in (i, j)] + [juntas]
    anel = cadeias[0] if cadeias else []
    if len(anel) > 1 and math.dist(anel[0], anel[-1]) < 1:
        anel.pop()
    return anel


def sem_pontas(anel: list[Ponto], angulo: float = ANGULO) -> list[Ponto]:
    """Tira os bicos: o vértice onde o traço quase volta para trás (uma alça, um retorno)."""
    anel = list(anel)
    mudou = True
    while mudou and len(anel) > 3:
        mudou = False
        for i in range(len(anel)):
            a, v, b = anel[i - 1], anel[i], anel[(i + 1) % len(anel)]
            ida = math.atan2(a[1] - v[1], a[0] - v[0])
            volta = math.atan2(b[1] - v[1], b[0] - v[0])
            abertura = abs((ida - volta + math.pi) % (2 * math.pi) - math.pi)
            if math.degrees(abertura) < angulo:
                del anel[i]
                mudou = True
                break
    return anel


def dentro(p: Ponto, anel: list[Ponto]) -> bool:
    """O ponto está dentro do polígono? (o raio que cruza a borda um número ímpar de vezes)"""
    x, y = p
    cruza = False
    for (ax, ay), (bx, by) in zip(anel, anel[1:] + anel[:1], strict=True):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            cruza = not cruza
    return cruza


def centro(anel: list[Ponto]) -> Ponto:
    """O centro de gravidade do polígono."""
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(anel, anel[1:] + anel[:1], strict=True):
        cruz = x0 * y1 - x1 * y0
        a += cruz
        cx += (x0 + x1) * cruz
        cy += (y0 + y1) * cruz
    return (cx / (3 * a), cy / (3 * a))


def saida(origem: Ponto, direcao: Ponto, anel: list[Ponto]) -> float:
    """A que distância o raio que sai da origem nessa direção cruza a avenida pela última vez."""
    ox, oy = origem
    dx, dy = direcao
    maior = 0.0
    for (ax, ay), (bx, by) in zip(anel, anel[1:] + anel[:1], strict=True):
        ex, ey = bx - ax, by - ay
        det = dx * ey - dy * ex
        if abs(det) < 1e-12:
            continue
        t = ((ax - ox) * ey - (ay - oy) * ex) / det
        u = ((ax - ox) * dy - (ay - oy) * dx) / det
        if t >= 0 and 0 <= u <= 1:
            maior = max(maior, t)
    return maior


def ate_a_borda(origem: Ponto, direcao: Ponto, margem: float) -> float:
    """A distância, na direção dada, até a borda do quadro (menos a margem)."""
    ox, oy = origem
    dx, dy = direcao
    limites = []
    if dx > 1e-12:
        limites.append((LARGURA - margem - ox) / dx)
    if dx < -1e-12:
        limites.append((margem - ox) / dx)
    if dy > 1e-12:
        limites.append((ALTURA - margem - oy) / dy)
    if dy < -1e-12:
        limites.append((margem - oy) / dy)
    return max(0.0, min(limites))


class Projecao:
    """UTM → SVG: o Contorno cabe no meio do quadro, com a faixa em volta; o norte para cima."""

    def __init__(self, anel_utm: list[Ponto]):
        xs = [p[0] for p in anel_utm]
        ys = [p[1] for p in anel_utm]
        largura, altura = max(xs) - min(xs), max(ys) - min(ys)
        self.escala = min((LARGURA - 2 * FAIXA) / largura, (ALTURA - 2 * FAIXA) / altura)
        self.meio_utm = ((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2)

    def __call__(self, p: Ponto) -> Ponto:
        return (
            LARGURA / 2 + (p[0] - self.meio_utm[0]) * self.escala,
            ALTURA / 2 - (p[1] - self.meio_utm[1]) * self.escala,
        )


def na_borda(p: Ponto, anel: list[Ponto], meio: Ponto, escala: float) -> Ponto:
    """A casa de fora vai para a faixa entre a avenida e a borda, na direção do ponto real."""
    vx, vy = p[0] - meio[0], p[1] - meio[1]
    comprimento = math.hypot(vx, vy)
    direcao = (vx / comprimento, vy / comprimento)
    avenida = saida(meio, direcao, anel)
    borda = (meio[0] + direcao[0] * avenida, meio[1] + direcao[1] * avenida)
    alem = max(0.0, comprimento - avenida) / escala  # em metros
    folga = ate_a_borda(borda, direcao, RESPIRO) - RESPIRO
    t = RESPIRO + max(0.0, folga) * (1 - math.exp(-alem / DISTANCIA))
    return (round(borda[0] + direcao[0] * t, 1), round(borda[1] + direcao[1] * t, 1))


def caminho(anel: list[Ponto]) -> str:
    return "M" + " ".join(f"{x:.1f} {y:.1f}" for x, y in anel) + "Z"


#: As regionais que cobrem a área da avenida não ganham nome na faixa: o mapa já é delas.
DO_CENTRO = {"centro-sul", "hipercentro"}
#: Onde fica o nome da regional na faixa, de 0 (na avenida) a 1 (na borda do quadro).
NA_FAIXA = 0.45


def nome_da_regiao(chave: str) -> str:
    """'centro-sul' → 'Centro-Sul', 'venda-nova' → 'Venda Nova', como na base de endereços."""
    nome = "-".join(w.capitalize() for w in chave.split("-"))
    return nome.replace("Venda-Nova", "Venda Nova")


#: Na vista da cidade, a folga entre a BH e a borda do quadro, e a do traço simplificado.
MARGEM = 10
TOLERANCIA_CIDADE = 0.5


def cidade(
    anel_utm: list[Ponto],
    regioes: dict[str, Any],
    casas: list[dict[str, Any]],
    refs: dict[str, Any] | None = None,
) -> dict:
    """A BH inteira em escala, no mesmo quadro: as regionais, a avenida e as casas no lugar."""
    todos = [tuple(p) for r in regioes.values() for anel in r["aneis"] for p in anel]
    xs, ys = [p[0] for p in todos], [p[1] for p in todos]
    escala = min(
        (LARGURA - 2 * MARGEM) / (max(xs) - min(xs)), (ALTURA - 2 * MARGEM) / (max(ys) - min(ys))
    )
    mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2

    def proj(p: Ponto) -> Ponto:
        return (LARGURA / 2 + (p[0] - mx) * escala, ALTURA / 2 - (p[1] - my) * escala)

    def traco(anel: list[Ponto], tolerancia: float) -> list[Ponto]:
        projetado = [proj(tuple(p)) for p in anel]
        return simplificar(projetado + projetado[:1], tolerancia)[:-1]

    saida_regioes = []
    for chave, regiao in sorted(regioes.items()):
        aneis = [traco(a, TOLERANCIA_CIDADE) for a in regiao["aneis"]]
        rx, ry = centro(max(aneis, key=len))
        pontos = [p for a in aneis for p in a]
        caixa = [min(p[0] for p in pontos), min(p[1] for p in pontos)]
        caixa += [max(p[0] for p in pontos), max(p[1] for p in pontos)]
        saida_regioes.append(
            {
                "nome": nome_da_regiao(chave),
                "moradores": regiao.get("moradores"),
                "caminho": " ".join(caminho(a) for a in aneis),
                "x": round(rx, 1),
                "y": round(ry, 1),
                "caixa": [round(v, 1) for v in caixa],
            }
        )
    avenida = traco(anel_utm, 0.2)
    no_mapa = []
    for c in casas:
        if not c.get("utm") or c.get("fora_do_mapa"):
            continue
        x, y = proj(tuple(c["utm"]))
        de_dentro = dentro((x, y), avenida)
        no_mapa.append({"nome": c["nome"], "x": round(x, 1), "y": round(y, 1), "dentro": de_dentro})
    meio = centro(avenida)
    return {
        "metros_por_unidade": round(1 / escala, 1),
        # Para o site pôr no mapa o ponto do aparelho (UTM 23 S, SIRGAS 2000), no "perto de mim".
        "projecao": {"meio": [round(mx, 1), round(my, 1)], "escala": round(escala, 7)},
        "regioes": saida_regioes,
        "contorno": caminho(avenida),
        "pontos": [[round(x, 1), round(y, 1)] for x, y in avenida],
        "centro": [round(meio[0], 1), round(meio[1], 1)],
        "casas": no_mapa,
        "referencias": referencias.no_quadro(refs, proj, TOLERANCIA_CIDADE) if refs else None,
    }


def rotulos(regioes: dict[str, Any], proj: Projecao, anel: list[Ponto], meio: Ponto) -> list[dict]:
    """O nome de cada regional de fora na faixa, na direção do meio dela: "a Pampulha é para lá"."""
    saida_ = []
    for chave, regiao in regioes.items():
        if chave in DO_CENTRO:
            continue
        maior = max(regiao["aneis"], key=len)
        alvo = centro([proj(tuple(p)) for p in maior])
        vx, vy = alvo[0] - meio[0], alvo[1] - meio[1]
        comprimento = math.hypot(vx, vy)
        direcao = (vx / comprimento, vy / comprimento)
        avenida = saida(meio, direcao, anel)
        borda = (meio[0] + direcao[0] * avenida, meio[1] + direcao[1] * avenida)
        t = ate_a_borda(borda, direcao, RESPIRO) * NA_FAIXA
        x, y = borda[0] + direcao[0] * t, borda[1] + direcao[1] * t
        saida_.append({"nome": nome_da_regiao(chave), "x": round(x, 1), "y": round(y, 1)})
    return sorted(saida_, key=lambda r: r["nome"])


def desenho(
    partes_utm: list[list[Ponto]],
    casas: list[dict[str, Any]],
    extraido_em: str,
    regioes: dict[str, Any] | None = None,
    refs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """O que o site precisa: o traçado da avenida e o ponto de cada casa no quadro."""
    anel_utm = encadear(partes_utm)
    proj = Projecao(anel_utm)
    projetado = sem_pontas([proj(p) for p in anel_utm])
    anel = simplificar(projetado + projetado[:1], TOLERANCIA)[:-1]
    meio = centro(anel)
    no_mapa = []
    for c in casas:
        if not c.get("utm") or c.get("fora_do_mapa"):
            continue
        p = proj(tuple(c["utm"]))
        de_dentro = dentro(p, anel)
        if de_dentro:
            x, y = round(p[0], 1), round(p[1], 1)
        else:
            x, y = na_borda(p, anel, meio, proj.escala)
        casa = {"nome": c["nome"], "x": x, "y": y, "dentro": de_dentro}
        casa |= {k: c[k] for k in ("sigla", "bairro", "regional", "endereco") if c.get(k)}
        no_mapa.append(casa)
    return {
        "fonte": (
            "BHMap, Prefeitura de Belo Horizonte (Avenida do Contorno, base de endereços, "
            "regionais e pontos de referência)"
        ),
        "extraido_em": extraido_em,
        "largura": LARGURA,
        "altura": ALTURA,
        "contorno": caminho(anel),
        "pontos": [[round(x, 1), round(y, 1)] for x, y in anel],
        "centro": [round(meio[0], 1), round(meio[1], 1)],
        "regioes": rotulos(regioes, proj, anel, meio) if regioes else [],
        "casas": no_mapa,
        "referencias": referencias.no_quadro(refs, proj, 0.6, anel) if refs else None,
        "cidade": cidade(anel_utm, regioes, casas, refs) if regioes else None,
        # As que ficam fora de propósito (outra cidade, não é um lugar): o site não as conta
        # como casa nova sem lugar.
        "fora": sorted(c["nome"] for c in casas if c.get("fora_do_mapa")),
    }


def pedacos(camada: dict[str, Any]) -> list[list[Ponto]]:
    """Os pedaços da avenida, como o BHMap manda (uma MultiLineString)."""
    return [parte for f in camada["features"] for parte in linhas(f["geometry"])]


def gravar(cliente: ClienteEducado, casas: list[dict[str, Any]], extraido_em: str) -> dict:
    regioes = json.loads(REGIOES.read_text("utf-8"))["regioes"]
    avenida = pedacos(ler_json(cliente.obter(AVENIDA)))
    dados = desenho(avenida, casas, extraido_em, regioes, referencias.buscar(cliente))
    SAIDA.write_text(json.dumps(dados, ensure_ascii=False, separators=(",", ":")), "utf-8")
    return dados
