"""Um dia de BH, de ônibus: a matriz de origem e destino da bilhetagem → site/src/lib/onibus.json.

A Prefeitura publica uma linha por viagem, já com as baldeações juntas: a hora e o hexágono em
que a pessoa embarcou e o hexágono aonde ela foi. O arquivo tem um código por cartão, que aqui
nem é pedido à fonte (LGPD): só saem somas, e lugar com pouca gente não aparece.

    uv run python -m pipeline.onibus            # o dia útil mais novo
    uv run python -m pipeline.onibus 2026-11-04 # um dia escolhido (greve e feriado enganam)
"""

import csv
import json
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from datetime import date, datetime
from pathlib import Path
from typing import Any

from connectors.http import ClienteEducado
from connectors.leis import BRASILIA
from pipeline.bacias import Projecao
from pipeline.territorios import CKAN, DadosMudaram, camada, dentro

SAIDA = Path(__file__).resolve().parents[1] / "site/src/lib/onibus.json"
CONJUNTO = "matriz-origem-destino"
GRADE = "usuarios-transporte-publico-origem"
CAMPOS = "FAIXA_HORARIA_ORIGEM,H3_ORIGEM,H3_DESTINO"
PAGINA = 32_000  # o máximo que o CKAN devolve por vez
TAMANHO_MAXIMO = 20_000_000

INICIO = 3  # o dia começa às 3h, quando quase ninguém anda de ônibus
MANHA = range(INICIO, 9)  # quem sai até 8h59
MINIMO_NO_LUGAR = 50  # embarques e chegadas no dia, para o hexágono aparecer
MINIMO_NO_CAMINHO = 10  # viagens de uma região para um hexágono

REGIOES = {
    "B": "Barreiro",
    "CS": "Centro-Sul",
    "HC": "Centro-Sul",
    "L": "Leste",
    "N": "Norte",
    "NE": "Nordeste",
    "NO": "Noroeste",
    "O": "Oeste",
    "P": "Pampulha",
    "VN": "Venda Nova",
}
FORA = "Fora de BH"
# Centro, Lourdes, Barro Preto, Savassi e Santo Agostinho: o miolo que enche de manhã.
MIOLO = {"HC1", "CS1"}

Ponto = tuple[float, float]
Viagem = tuple[int, str, str]


def regiao(territorio: str | None) -> str:
    return REGIOES[re.sub(r"\d", "", territorio)] if territorio else FORA


def dias_uteis(recursos: list[dict[str, Any]]) -> dict[date, dict[str, Any]]:
    """Os arquivos de segunda a sexta. O dia está no nome do arquivo; o título às vezes erra."""
    saida = {}
    for r in recursos:
        if achou := re.search(r"od_(\d{4})(\d{2})(\d{2})\.csv$", r["url"]):
            dia = date(*map(int, achou.groups()))
            if dia.weekday() < 5:
                saida[dia] = r
    if not saida:
        raise DadosMudaram("nenhum dia útil na matriz: o nome do arquivo mudou?")
    return dict(sorted(saida.items()))


def centros(grade: list[dict[str, Any]]) -> dict[str, Ponto]:
    """O meio de cada hexágono, em metros (UTM 23S)."""
    saida = {}
    for r in grade:
        texto = re.search(r"\(\(([^()]*)\)", r["GEOMETRIA"])
        if not texto:
            raise DadosMudaram("hexágono sem contorno")
        pontos = [tuple(map(float, p.split())) for p in texto.group(1).split(",")][:-1]
        saida[r["COD_HEX_H3"]] = (
            sum(p[0] for p in pontos) / len(pontos),
            sum(p[1] for p in pontos) / len(pontos),
        )
    return saida


def pai(h3: str) -> str:
    """O hexágono sete vezes maior que contém este: do nível 9 para o 8 da grade H3."""
    n = int(h3, 16)
    if (n >> 52) & 0xF != 9:
        raise DadosMudaram(f"{h3} não é do nível 9 da grade H3")
    return f"{(n & ~(0xF << 52)) | (8 << 52) | (7 << 18):x}"


def _posicao(h3: str) -> int:
    """Qual dos sete pedaços do maior é este; o 0 é o do meio."""
    return (int(h3, 16) >> 18) & 7


def _media(pontos: list[Ponto]) -> Ponto:
    return (statistics.fmean(p[0] for p in pontos), statistics.fmean(p[1] for p in pontos))


def maiores(meios: dict[str, Ponto]) -> tuple[dict[str, Ponto], list[Ponto]]:
    """O meio dos hexágonos maiores e o contorno deles, em metros a partir do meio.

    Na borda da cidade falta o pedaço central, e o meio sai da posição dos outros.
    """
    grupos: dict[str, dict[int, Ponto]] = defaultdict(dict)
    for h, p in meios.items():
        grupos[pai(h)][_posicao(h)] = p
    cheios = [g for g in grupos.values() if len(g) == 7]
    if not cheios:
        raise DadosMudaram("nenhum hexágono completo na grade")
    desvio = {d: _media([(g[d][0] - g[0][0], g[d][1] - g[0][1]) for g in cheios]) for d in range(7)}
    saida = {
        h: _media([(x - desvio[d][0], y - desvio[d][1]) for d, (x, y) in g.items()])
        for h, g in grupos.items()
    }
    # Cada ponta fica no encontro de três hexágonos: o meio deste e o de dois vizinhos seguidos.
    raio = math.hypot(*desvio[1]) * math.sqrt(7)
    vizinhos = []
    for x, y in saida.values():
        perto = [
            (a - x, b - y) for a, b in saida.values() if 0 < math.dist((x, y), (a, b)) < 1.3 * raio
        ]
        if len(perto) == 6:
            vizinhos.append(sorted(perto, key=lambda v: math.atan2(v[1], v[0])))
    if not vizinhos:
        raise DadosMudaram("nenhum hexágono com os seis vizinhos")
    v = [_media([lista[i] for lista in vizinhos]) for i in range(6)]
    pontas = [
        ((v[i][0] + v[(i + 1) % 6][0]) / 3, (v[i][1] + v[(i + 1) % 6][1]) / 3) for i in range(6)
    ]
    return saida, pontas


def acumular(saldo: list[int]) -> list[int]:
    soma, saida = 0, []
    for v in saldo:
        soma += v
        saida.append(soma)
    return saida


def somar(
    viagens: Iterable[Viagem], meios: dict[str, Ponto], onde: dict[str, str | None]
) -> dict[str, Any]:
    """As contas do dia. `onde` diz o território de cada hexágono pequeno."""
    horas = range(INICIO, 24)
    por_hora: Counter = Counter()
    saldo: dict[str, list[int]] = defaultdict(lambda: [0] * len(horas))
    movimento: Counter = Counter()
    miolo = [0] * len(horas)
    distancias: dict[str, list[float]] = defaultdict(list)
    vao: dict[str, Counter] = defaultdict(Counter)
    caminhos: dict[str, Counter] = defaultdict(Counter)
    total = fora_da_grade = 0
    for hora, de, para in viagens:
        total += 1
        if hora not in horas:
            continue
        i = hora - INICIO
        por_hora[hora] += 1
        if de not in meios or para not in meios:
            fora_da_grade += 1
            continue
        for h, sinal in ((de, -1), (para, 1)):
            saldo[pai(h)][i] += sinal
            movimento[pai(h)] += 1
            if onde[h] in MIOLO:
                miolo[i] += sinal
        if hora in MANHA and onde[de]:
            r = regiao(onde[de])
            distancias[r].append(math.dist(meios[de], meios[para]) / 1000)
            vao[r][regiao(onde[para])] += 1
            caminhos[r][pai(para)] += 1
    if not total or fora_da_grade > 0.1 * total:
        raise DadosMudaram(f"{fora_da_grade} de {total} viagens fora da grade")
    return {
        "viagens": total,
        "fora_da_grade": fora_da_grade,
        "por_hora": [por_hora[h] for h in horas],
        "miolo": acumular(miolo),
        "saldo": {h: acumular(s) for h, s in saldo.items() if movimento[h] >= MINIMO_NO_LUGAR},
        "regioes": [
            {
                "nome": r,
                "viagens": len(d),
                "km": round(statistics.median(d), 1),
                "vao": dict(vao[r].most_common()),
                "caminhos": {h: n for h, n in caminhos[r].items() if n >= MINIMO_NO_CAMINHO},
            }
            for r, d in sorted(distancias.items(), key=lambda x: -statistics.median(x[1]))
        ],
    }


def montar(
    viagens: Iterable[Viagem], grade: list[dict[str, Any]], features: list[dict[str, Any]]
) -> dict[str, Any]:
    meios = centros(grade)
    onde = {
        h: next(
            (
                f["properties"]["IDENT_TERRITORIO_GEST_COMPART"]
                for f in features
                if dentro(*p, f["geometry"])
            ),
            None,
        )
        for h, p in meios.items()
    }
    contas = somar(viagens, meios, onde)
    grandes, pontas = maiores(meios)
    # A região de um hexágono grande é a da maior parte dos pedaços dele.
    partes: dict[str, Counter] = defaultdict(Counter)
    for h, t in onde.items():
        partes[pai(h)][regiao(t)] += 1

    proj = Projecao(features)  # a mesma do Meu território, para caber no mapa dele
    saldos, regioes = contas.pop("saldo"), contas.pop("regioes")
    ordem = sorted(saldos)
    lugar = {h: i for i, h in enumerate(ordem)}
    return {
        **contas,
        "inicio": INICIO,
        "hexagono": [[round(x * proj.escala, 2), round(-y * proj.escala, 2)] for x, y in pontas],
        "lugares": [
            {
                "x": round(proj(grandes[h])[0], 1),
                "y": round(proj(grandes[h])[1], 1),
                "regiao": partes[h].most_common(1)[0][0],
                "saldo": saldos[h],
            }
            for h in ordem
        ],
        "regioes": [
            {
                **r,
                "caminhos": sorted([lugar[h], n] for h, n in r["caminhos"].items() if h in lugar),
            }
            for r in regioes
        ],
    }


def baixar(cliente: ClienteEducado, recurso: str) -> Iterator[Viagem]:
    lidas = 0
    while True:
        url = (
            f"{CKAN}/datastore_search?resource_id={recurso}&limit={PAGINA}&offset={lidas}"
            f"&fields={CAMPOS}&sort=_id&records_format=csv"
        )
        resposta = json.loads(cliente.obter(url, maximo=TAMANHO_MAXIMO))["result"]
        pagina = list(csv.reader(resposta["records"].splitlines()))
        for hora, de, para in pagina:
            yield int(hora), de, para
        lidas += len(pagina)
        if lidas >= resposta["total"]:
            return
        if not pagina:
            raise DadosMudaram("a matriz veio pela metade")


def main() -> None:
    cliente = ClienteEducado()

    def pacote(nome: str) -> list[dict[str, Any]]:
        resposta = cliente.obter(f"{CKAN}/package_show?id={nome}")
        return json.loads(resposta)["result"]["resources"]

    dias = dias_uteis(pacote(CONJUNTO))
    dia = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else max(dias)
    malha = [r for r in pacote(GRADE) if r["format"] == "CSV"][-1]["id"]
    grade = json.loads(
        cliente.obter(
            f"{CKAN}/datastore_search?resource_id={malha}&limit=10000", maximo=TAMANHO_MAXIMO
        )
    )["result"]["records"]
    dados = {
        "fonte": "Prefeitura de Belo Horizonte, matriz de origem e destino da bilhetagem",
        "url": f"https://ckan.pbh.gov.br/dataset/{CONJUNTO}",
        "dia": dia.isoformat(),
        "extraido_em": datetime.now(BRASILIA).date().isoformat(),
        **montar(
            baixar(cliente, dias[dia]["id"]),
            grade,
            camada(cliente, "TERRITORIO_GESTAO_COMPART")["features"],
        ),
    }
    texto = json.dumps(dados, ensure_ascii=False, separators=(",", ":"))
    SAIDA.write_text(texto + "\n", "utf-8", newline="\n")
    for r in dados["regioes"]:
        print(r["nome"], r["viagens"], r["km"], list(r["vao"].items())[:3])
    print(dia, dados["viagens"], "viagens;", len(dados["lugares"]), "lugares;", dados["miolo"])
    print(f"{SAIDA.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
