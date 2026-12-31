"""Os pontos de referência do mapa das casas: onde a pessoa se acha antes de achar a casa.

Tudo vem do BHMap (IDE-BHGEO), pelo mesmo WFS aberto do traçado da avenida:

- as praças (`PRACA`): Praça Sete, Praça da Liberdade e Praça da Estação (a Rui Barbosa);
- os lugares da camada `REFERENCIA`: Mercado Central, Rodoviária e Mineirão;
- as avenidas Afonso Pena e Amazonas (`LOGRADOURO`);
- o metrô: as estações da Linha 1 (`ESTACAO_METRO`) e o trilho (`LINHA_METRO`), só o que passa
  perto delas (a camada também tem pátios e o traçado da Linha 2, que ainda não abriu);
- a Lagoa da Pampulha (`LAGOA_PAMPULHA`, o maior polígono, que é o espelho d'água);
- o meio de cada bairro (`BAIRRO_POPULAR`), de onde o "perto de mim" mede os 15 minutos a pé.

`pipeline/contorno.py` põe tudo nas duas vistas: no Contorno, só o que fica dentro da avenida
(as linhas, cortadas nela); na BH inteira, tudo (ADR 0021).
"""

import math
from itertools import pairwise
from typing import Any
from urllib.parse import quote

from connectors.http import ClienteEducado
from pipeline.bacias import ler_json, linhas, simplificar

Ponto = tuple[float, float]

WFS = (
    "https://bhmap.pbh.gov.br/v2/api/idebhgeo/wfs?service=WFS&version=2.0.0&request=GetFeature"
    "&outputFormat=application/json&typeNames=ide_bhgeo:{}"
)

#: Os pontos: nome no mapa, tipo (o ícone), camada e o filtro dela.
PONTOS = [
    ("Praça Sete", "praca", "PRACA", "NOME_LOGRADOURO='SETE DE SETEMBRO'"),
    ("Praça da Liberdade", "praca", "PRACA", "NOME_LOGRADOURO='DA LIBERDADE'"),
    ("Praça da Estação", "praca", "PRACA", "NOME_LOGRADOURO='RUI BARBOSA'"),
    ("Mercado Central", "lugar", "REFERENCIA", "ID_REF=493"),
    ("Rodoviária", "lugar", "REFERENCIA", "ID_REF=67"),
    ("Mineirão", "lugar", "REFERENCIA", "ID_REF=767"),
]
AVENIDAS = [("Av. Afonso Pena", "AFONSO PENA"), ("Av. Amazonas", "AMAZONAS")]
LINHA_DO_METRO = "LINHA 1"
#: Até quantos metros da linha entre as estações um pedaço de trilho conta como da Linha 1.
PERTO_DO_TRILHO = 250
#: Os nomes das estações vêm sem acento.
ACENTOS = {
    "SAO": "São",
    "JOSE": "José",
    "CANDIDO": "Cândido",
    "INES": "Inês",
    "EFIGENIA": "Efigênia",
}
MINUSCULAS = {"DE", "DA", "DO", "DAS", "DOS"}


def nome_da_estacao(nome: str) -> str:
    """'SANTA  INES' → 'Santa Inês', 'PRIMEIRO DE MAIO' → 'Primeiro de Maio'."""
    palavras = nome.split()
    return " ".join(
        ACENTOS.get(p) or (p.lower() if p in MINUSCULAS and i else p.capitalize())
        for i, p in enumerate(palavras)
    )


def area(anel: list[Ponto]) -> float:
    return (
        abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(anel, anel[1:] + anel[:1], strict=True)))
        / 2
    )


def meio_do_poligono(geometria: dict[str, Any]) -> Ponto:
    """O centro do maior anel (a praça, o prédio); num ponto, o próprio ponto."""
    if geometria["type"] == "Point":
        x, y = geometria["coordinates"][:2]
        return (float(x), float(y))
    from pipeline.contorno import centro

    return centro(max(linhas(geometria), key=area))


def emendar(partes: list[list[Ponto]], folga: float = 1.0) -> list[list[Ponto]]:
    """Junta os pedaços que se tocam pela ponta, para a linha virar poucos traços longos."""
    restantes = [list(p) for p in partes if len(p) > 1]
    feitos = []
    while restantes:
        linha = restantes.pop(0)
        juntou = True
        while juntou:
            juntou = False
            for i, p in enumerate(restantes):
                if math.dist(linha[-1], p[0]) < folga:
                    linha += p[1:]
                elif math.dist(linha[-1], p[-1]) < folga:
                    linha += p[::-1][1:]
                elif math.dist(linha[0], p[-1]) < folga:
                    linha = p[:-1] + linha
                elif math.dist(linha[0], p[0]) < folga:
                    linha = p[::-1][:-1] + linha
                else:
                    continue
                restantes.pop(i)
                juntou = True
                break
        feitos.append(linha)
    return feitos


def em_ordem(estacoes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """As estações na ordem da linha: de uma ponta, sempre a mais perto que falta."""
    if len(estacoes) < 3:
        return estacoes
    pares = [(a, b) for a in estacoes for b in estacoes if a is not b]
    ponta = max(pares, key=lambda ab: math.dist(ab[0]["utm"], ab[1]["utm"]))[0]
    fila, resto = [ponta], [e for e in estacoes if e is not ponta]
    while resto:
        perto = min(resto, key=lambda e: math.dist(e["utm"], fila[-1]["utm"]))
        fila.append(perto)
        resto.remove(perto)
    return fila


def distancia_ao_traco(p: Ponto, traco: list[Ponto]) -> float:
    melhor = math.inf
    for a, b in pairwise(traco):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ((dx * dx + dy * dy) or 1)
        t = max(0.0, min(1.0, t))
        melhor = min(melhor, math.dist(p, (a[0] + t * dx, a[1] + t * dy)))
    return melhor


def ler(camadas: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Das respostas do WFS (camada → GeoJSON) para pontos, linhas e a lagoa, em UTM."""
    pontos = []
    for nome, tipo, camada, filtro in PONTOS:
        campo, valor = filtro.split("=", 1)
        valor = valor.strip("'")
        achadas = [
            f for f in camadas[camada]["features"] if str(f["properties"].get(campo)) == valor
        ]
        if achadas:
            pontos.append(
                {"nome": nome, "tipo": tipo, "utm": meio_do_poligono(achadas[0]["geometry"])}
            )
    estacoes = em_ordem(
        [
            {
                "nome": nome_da_estacao(f["properties"]["NOME"]),
                "tipo": "metro",
                "utm": meio_do_poligono(f["geometry"]),
            }
            for f in camadas["ESTACAO_METRO"]["features"]
            if f["properties"].get("LINHA_METRO_ESTACAO") == LINHA_DO_METRO
        ]
    )
    pontos += estacoes
    linhas_ = []
    por_nome = {f["properties"]["NOME_LOGRADOURO"]: f for f in camadas["LOGRADOURO"]["features"]}
    for nome, logradouro in AVENIDAS:
        if logradouro in por_nome:
            partes = emendar(linhas(por_nome[logradouro]["geometry"]))
            linhas_.append({"nome": nome, "tipo": "avenida", "partes": partes})
    entre_estacoes = [e["utm"] for e in estacoes]
    if len(entre_estacoes) > 1:
        trilho = [
            parte
            for f in camadas["LINHA_METRO"]["features"]
            for parte in linhas(f["geometry"])
            if all(distancia_ao_traco(p, entre_estacoes) < PERTO_DO_TRILHO for p in parte)
        ]
        linhas_.append({"nome": "Metrô", "tipo": "metro", "partes": emendar(trilho)})
    aneis = [a for f in camadas["LAGOA_PAMPULHA"]["features"] for a in linhas(f["geometry"])]
    lagoa = max(aneis, key=area) if aneis else None
    bairros = {}
    for f in camadas.get("BAIRRO_POPULAR", {"features": []})["features"]:
        nome = (f["properties"].get("NOME") or "").strip()
        if nome and f["geometry"] and nome not in bairros:
            bairros[nome] = meio_do_poligono(f["geometry"])
    return {
        "pontos": pontos,
        "linhas": linhas_,
        "lagoa": lagoa,
        "bairros": [{"nome": n, "utm": bairros[n]} for n in sorted(bairros)],
    }


def buscar(cliente: ClienteEducado) -> dict[str, Any]:
    """As camadas, cada uma num pedido só (com o filtro, quando ele existe)."""
    filtros: dict[str, list[str]] = {}
    for _, _, camada, filtro in PONTOS:
        filtros.setdefault(camada, []).append(filtro)
    avenidas = ",".join(f"'{logradouro}'" for _, logradouro in AVENIDAS)
    pedidos = {camada: " OR ".join(f) for camada, f in filtros.items()} | {
        "ESTACAO_METRO": f"LINHA_METRO_ESTACAO='{LINHA_DO_METRO}'",
        "LOGRADOURO": f"TIPO_LOGRADOURO='AVENIDA' AND NOME_LOGRADOURO IN ({avenidas})",
        "LINHA_METRO": "",
        "LAGOA_PAMPULHA": "",
        "BAIRRO_POPULAR": "",
    }
    camadas = {}
    for camada, cql in pedidos.items():
        url = WFS.format(camada) + (f"&CQL_FILTER={quote(cql)}" if cql else "")
        camadas[camada] = ler_json(cliente.obter(url))
    return ler(camadas)


# No quadro ---------------------------------------------------------------------------------------


def _passo(p: Ponto, q: Ponto, t: float) -> Ponto:
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


def recortar(linha: list[Ponto], dentro_de) -> list[list[Ponto]]:
    """Os trechos da linha que ficam dentro (amostrando de unidade em unidade do desenho)."""
    trechos: list[list[Ponto]] = []
    atual: list[Ponto] = []
    for a, b in pairwise(linha):
        n = max(1, math.ceil(math.dist(a, b)))
        for i in range(n + (b is linha[-1])):
            p = _passo(a, b, i / n)
            if dentro_de(p):
                atual.append(p)
            elif atual:
                trechos.append(atual)
                atual = []
    if atual:
        trechos.append(atual)
    return [t for t in trechos if len(t) > 1]


def traco(partes: list[list[Ponto]]) -> str:
    return " ".join("M" + " ".join(f"{x:.1f} {y:.1f}" for x, y in p) for p in partes)


def comprimento(linha: list[Ponto]) -> float:
    return sum(math.dist(a, b) for a, b in pairwise(linha))


def lugares_do_nome(partes: list[list[Ponto]], passo: float = 14) -> list[list[float]]:
    """Onde o nome da linha pode ir, ao longo dela: [x, y, ângulo], sem ficar de cabeça para baixo.

    O site escolhe o que não cai embaixo de uma casa. Os do meio do traço mais longo vêm primeiro.
    """
    lugares = []
    for parte in sorted(partes, key=comprimento, reverse=True):
        total = comprimento(parte)
        andado, alvo = 0.0, passo
        candidatos = []
        for a, b in pairwise(parte):
            d = math.dist(a, b)
            while d and andado + d >= alvo:
                x, y = _passo(a, b, (alvo - andado) / d)
                angulo = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                if angulo > 90:
                    angulo -= 180
                elif angulo < -90:
                    angulo += 180
                meio = abs(alvo - total / 2)
                candidatos.append((meio, [round(x, 1), round(y, 1), round(angulo)]))
                alvo += passo
            andado += d
        lugares += [c for _, c in sorted(candidatos)]
    return lugares[:40]


def no_quadro(
    refs: dict[str, Any], proj, tolerancia: float, anel: list[Ponto] | None = None
) -> dict[str, Any]:
    """As referências projetadas no quadro; com `anel`, só o que fica dentro dele."""
    from pipeline.contorno import dentro

    def cabe(p: Ponto) -> bool:
        return anel is None or dentro(p, anel)

    pontos = []
    for p in refs["pontos"]:
        x, y = proj(p["utm"])
        if cabe((x, y)):
            pontos.append(
                {"nome": p["nome"], "tipo": p["tipo"], "x": round(x, 1), "y": round(y, 1)}
            )
    linhas_ = []
    for linha in refs["linhas"]:
        partes = []
        for parte in linha["partes"]:
            projetada = [proj(p) for p in parte]
            pedacos = recortar(projetada, cabe) if anel else [projetada]
            partes += [simplificar(t, tolerancia) for t in pedacos]
        partes = [p for p in partes if comprimento(p) > 2]
        if partes:
            linhas_.append(
                {
                    "nome": linha["nome"],
                    "tipo": linha["tipo"],
                    "caminho": traco(partes),
                    "lugares": lugares_do_nome(partes) if linha["tipo"] == "avenida" else [],
                }
            )
    lagoa = None
    if refs.get("lagoa") and anel is None:
        projetada = [proj(p) for p in refs["lagoa"]]
        anel_lagoa = simplificar(projetada + projetada[:1], tolerancia)[:-1]
        from pipeline.contorno import caminho, centro

        # O nome vai em cima do espelho d'água, para não cobrir o nome da regional.
        x, y = centro(anel_lagoa)[0], min(p[1] for p in anel_lagoa)
        lagoa = {
            "nome": "Lagoa da Pampulha",
            "caminho": caminho(anel_lagoa),
            "x": round(x, 1),
            "y": round(y, 1),
        }
    bairros = []
    if anel is None:
        for b in refs.get("bairros", []):
            x, y = proj(b["utm"])
            bairros.append([b["nome"], round(x, 1), round(y, 1)])
    return {"pontos": pontos, "linhas": linhas_, "lagoa": lagoa, "bairros": bairros}
