"""Quantos empregos cabem em uma hora: o acesso ao trabalho, do Ipea → site/src/lib/empregos.json.

O Ipea dividiu BH em hexágonos e calculou, para cada um, quantos empregos dá para alcançar em
uma hora de transporte público, de bicicleta, a pé e de carro. Aqui a conta vira uma parte do
total e ganha o nome do bairro. O estudo é de 2019, com moradores e renda do Censo de 2010.

    uv run python -m pipeline.empregos   # à mão, quando o Ipea publicar um ano novo
"""

import csv
import io
import json
import math
import sqlite3
import statistics
import struct
from datetime import datetime
from pathlib import Path
from typing import Any

from pyproj import Transformer
from shapely.geometry import Point, Polygon, shape
from shapely.ops import unary_union
from shapely.prepared import prep

from connectors.http import ClienteEducado
from connectors.leis import BRASILIA
from pipeline import regioes
from pipeline.bacias import Projecao, caminho
from pipeline.territorios import DadosMudaram, camada

SAIDA = Path(__file__).resolve().parents[1] / "site/src/lib/empregos.json"
BASE = "https://www.ipea.gov.br/geobr/aopdata/data"
ANO = 2019
MEIOS = {"publico": "public_transport", "bicicleta": "bicycle", "a_pe": "walk", "carro": "car"}
EM_UMA_HORA = "CMATT60"
TAMANHO_MAXIMO = 20_000_000
PERTO = 500  # metros entre um bairro pequeno e o hexágono que responde por ele

Ponto = tuple[float, float]
Linha = dict[str, str]


def tabela(conteudo: bytes, *colunas: str) -> dict[str, Linha]:
    """As linhas de um CSV do Ipea, por hexágono. Com pico e fora do pico, fica o pico."""
    texto = conteudo.decode("utf-8-sig")
    cabeca = texto.split("\n", 1)[0]
    separador = ";" if cabeca.count(";") > cabeca.count(",") else ","
    linhas = list(csv.DictReader(io.StringIO(texto), delimiter=separador))
    if not linhas or (falta := {"id_hex", *colunas} - set(linhas[0])):
        raise DadosMudaram(f"o arquivo do Ipea veio sem {falta if linhas else 'linhas'}")
    return {r["id_hex"]: r for r in linhas if r.get("peak", "1") == "1"}


def numero(texto: str) -> float:
    """O Ipea escreve alguns números como "6e+05" e deixa "NA" onde não há dado."""
    return 0.0 if texto in ("", "NA") else float(texto)


def contornos(gpkg: bytes) -> dict[str, list[Ponto]]:
    """As pontas de cada hexágono, em metros (UTM 23S), de um GeoPackage."""
    banco = sqlite3.connect(":memory:")
    banco.deserialize(gpkg)
    camadas = [n for (n,) in banco.execute("select table_name from gpkg_contents")]
    if len(camadas) != 1:
        raise DadosMudaram(f"esperava uma camada na grade, achei {camadas}")
    metros = Transformer.from_crs(4326, 31983, always_xy=True)
    saida = {}
    for geometria, h in banco.execute(f'select geom, id_hex from "{camadas[0]}"'):
        saida[h] = [metros.transform(*p) for p in _anel(geometria)]
    banco.close()
    return saida


def _anel(g: bytes) -> list[Ponto]:
    """O anel de fora de um polígono do GeoPackage: cabeçalho próprio e, depois, WKB."""
    envelope = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[(g[3] >> 1) & 7]
    o = 8 + envelope
    (tipo,) = struct.unpack_from("<I", g, o + 1)
    if tipo == 6:  # MultiPolygon de um polígono só
        o += 9
    elif tipo != 3:
        raise DadosMudaram(f"geometria do tipo {tipo} na grade")
    (n,) = struct.unpack_from("<I", g, o + 9)
    return [struct.unpack_from("<2d", g, o + 13 + 16 * i) for i in range(n - 1)]


def meio(anel: list[Ponto]) -> Ponto:
    return statistics.fmean(p[0] for p in anel), statistics.fmean(p[1] for p in anel)


def nos_bairros(
    meios: dict[str, Ponto], features: list[dict[str, Any]]
) -> tuple[dict[str, list[str]], dict[str, str]]:
    """Bairro → hexágonos dele, e hexágono → bairro. Só entram hexágonos com morador.

    Bairro menor que um hexágono fica com o mais próximo, que também responde pelo vizinho.
    """
    formas = {}
    for f in features:
        g = shape(f["geometry"])
        formas[f["properties"]["NOME"]] = g if g.is_valid else g.buffer(0)
    por_bairro: dict[str, list[str]] = {}
    por_hex: dict[str, str] = {}
    for nome, g in formas.items():
        dentro = prep(g)
        por_bairro[nome] = [h for h, p in meios.items() if dentro.contains(Point(p))]
        por_hex |= dict.fromkeys(por_bairro[nome], nome)
    for nome, lista in por_bairro.items():
        if not lista:
            p = formas[nome].representative_point()
            h = min(meios, key=lambda h: math.dist(meios[h], (p.x, p.y)))
            if math.dist(meios[h], (p.x, p.y)) <= PERTO:
                lista.append(h)
    for h in meios.keys() - por_hex.keys():  # o centro caiu na rua entre dois bairros
        por_hex[h] = min(formas, key=lambda n: formas[n].distance(Point(meios[h])))
    return {n: lista for n, lista in por_bairro.items() if lista}, por_hex


def metade(empregos: dict[str, float]) -> list[str]:
    """Os hexágonos com mais empregos que, juntos, somam metade do total."""
    falta = sum(empregos.values()) / 2
    saida = []
    for h in sorted(empregos, key=lambda h: (-empregos[h], h)):
        if falta <= 0:
            break
        saida.append(h)
        falta -= empregos[h]
    return saida


def miolo(
    lista: list[str], aneis: dict[str, list[Ponto]], empregos: dict[str, float]
) -> tuple[list[str], Polygon]:
    """O pedaço contínuo com mais empregos: os hexágonos dele e o contorno."""
    # Um metro a mais em volta, para hexágonos vizinhos virarem uma área só.
    area = unary_union([Polygon(aneis[h]).buffer(1) for h in lista])
    pedacos = [
        ([h for h in lista if g.contains(Point(meio(aneis[h])))], g)
        for g in getattr(area, "geoms", [area])
    ]
    return max(pedacos, key=lambda p: sum(empregos[h] for h in p[0]))


def montar(
    aneis: dict[str, list[Ponto]],
    gente: dict[str, Linha],
    uso: dict[str, Linha],
    acesso: dict[str, dict[str, Linha]],
    territorios: list[dict[str, Any]],
    bairros: list[dict[str, Any]],
) -> dict[str, Any]:
    empregos = {h: numero(r["T001"]) for h, r in uso.items()}
    total = sum(empregos.values())
    moradores = {h: numero(r["P001"]) for h, r in gente.items()}
    com_gente = [
        h for h in sorted(aneis) if moradores.get(h) and all(h in a for a in acesso.values())
    ]
    parte = {h: [100 * numero(acesso[m][h][EM_UMA_HORA]) / total for m in MEIOS] for h in com_gente}
    if not com_gente or max(max(v) for v in parte.values()) > 100.5:
        raise DadosMudaram("o acesso não combina com o total de empregos")

    def media(lista: list[str], casas: int = 1) -> list[float]:
        """A média dos moradores: um hexágono cheio pesa mais que um quase vazio."""
        peso = sum(moradores[h] for h in lista)
        return [
            round(sum(parte[h][i] * moradores[h] for h in lista) / peso, casas)
            for i in range(len(MEIOS))
        ]

    meios = {h: meio(aneis[h]) for h in com_gente}
    por_bairro, por_hex = nos_bairros(meios, bairros)
    nomes = sorted(por_bairro)
    indice = {n: i for i, n in enumerate(nomes)}
    lugar = {h: i for i, h in enumerate(com_gente)}
    decis: dict[int, list[str]] = {}
    for h in com_gente:
        if (d := gente[h]["R003"]) not in ("", "NA"):
            decis.setdefault(int(float(d)), []).append(h)
    if sorted(decis) != list(range(1, 11)):
        raise DadosMudaram(f"esperava dez faixas de renda, achei {sorted(decis)}")

    proj = Projecao(territorios)  # a mesma do Meu território, para caber no mapa dele
    pontas = [
        (
            statistics.fmean(aneis[h][i][0] - meios[h][0] for h in com_gente),
            statistics.fmean(aneis[h][i][1] - meios[h][1] for h in com_gente),
        )
        for i in range(6)
    ]
    nucleo, area = miolo(metade(empregos), aneis, empregos)
    return {
        "total": round(total),
        "moradores": round(sum(moradores[h] for h in com_gente)),
        "meios": list(MEIOS),
        "bh": media(com_gente),
        "decis": [media(decis[d]) for d in range(1, 11)],
        # Quantos moradores alcançam menos de um décimo dos empregos de transporte público.
        "longe": round(
            100
            * sum(moradores[h] for h in com_gente if parte[h][0] < 10)
            / sum(moradores[h] for h in com_gente)
        ),
        "miolo": {
            "empregos": round(100 * sum(empregos[h] for h in nucleo) / total),
            "da_cidade": round(100 * len(nucleo) / len(aneis), 1),
            "d": caminho([list(area.exterior.coords)], proj, fechar=True),
        },
        "hexagono": [[round(x * proj.escala, 2), round(-y * proj.escala, 2)] for x, y in pontas],
        "bairros": [
            {"nome": n, "parte": media(por_bairro[n]), "hex": [lugar[h] for h in por_bairro[n]]}
            for n in nomes
        ],
        "lugares": [
            [
                *(round(v, 1) for v in proj(meios[h])),
                indice.get(por_hex[h], -1),
                *(round(v) for v in parte[h]),
            ]
            for h in com_gente
        ],
    }


def main() -> None:
    cliente = ClienteEducado()

    def baixar(caminho_: str) -> bytes:
        return cliente.obter(f"{BASE}/{caminho_}", maximo=TAMANHO_MAXIMO)

    dados = {
        "url": "https://www.ipea.gov.br/acessooportunidades/dados/",
        "ano": ANO,
        "extraido_em": datetime.now(BRASILIA).date().isoformat(),
        **montar(
            contornos(baixar("grid/bho/hex_grid_bho.gpkg")),
            tabela(baixar("population/bho/2010/population_2010_bho.csv"), "P001", "R003"),
            tabela(baixar(f"land_use/bho/{ANO}/landuse_{ANO}_bho.csv"), "T001"),
            {
                nome: tabela(baixar(f"access/bho/{ANO}/{m}/access_{ANO}_{m}_bho.csv"), EM_UMA_HORA)
                for nome, m in MEIOS.items()
            },
            camada(cliente, "TERRITORIO_GESTAO_COMPART")["features"],
            regioes.baixar(cliente, "BAIRRO_POPULAR")["features"],
        ),
    }
    texto = json.dumps(dados, ensure_ascii=False, separators=(",", ":"))
    SAIDA.write_text(texto + "\n", "utf-8", newline="\n")
    print(dados["total"], "empregos;", dados["moradores"], "moradores; BH", dados["bh"])
    print("do mais pobre ao mais rico:", [d[0] for d in dados["decis"]], "longe:", dados["longe"])
    print(
        len(dados["lugares"]),
        "hexágonos;",
        len(dados["bairros"]),
        "bairros;",
        {k: v for k, v in dados["miolo"].items() if k != "d"},
    )
    print(f"{SAIDA.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
