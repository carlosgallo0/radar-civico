"""Calcula os relevos da capa (todos, menos a serra do Curral) e grava em site/src/lib/relevos.json.

Relevo aberto Terrain Tiles (Mapzen/AWS). Os ladrilhos baixados ficam na pasta indicada. Uso:
uv run --with numpy --with pillow python site/ferramentas/relevo.py <pasta dos ladrilhos>
"""

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from connectors.http import ClienteEducado  # noqa: E402

SAIDA = RAIZ / "site/src/lib/relevos.json"
LADRILHOS = "https://elevation-tiles-prod.s3.amazonaws.com/terrarium"
FRONTEIRA = (
    "https://servicodados.ibge.gov.br/api/v3/malhas/{}"
    "?formato=application/vnd.geo+json&qualidade=intermediaria"
)
LARGURA, ALTURA = 1600, 420
CAMADAS = ["longe", "crista", "encosta", "perto"]
RAIO_DA_TERRA = 6_371_000 * 7 / 6  # com a refração do ar

pasta = Path(sys.argv[1])
pasta.mkdir(parents=True, exist_ok=True)
cliente = ClienteEducado(contato="site/ferramentas/relevo.py", pausa=1.0)
em_memoria: dict[tuple, np.ndarray] = {}


def ladrilho(z: int, x: int, y: int) -> np.ndarray:
    if (z, x, y) not in em_memoria:
        arquivo = pasta / f"{z}-{x}-{y}.png"
        if not arquivo.exists():
            arquivo.write_bytes(cliente.obter(f"{LADRILHOS}/{z}/{x}/{y}.png"))
        cor = np.asarray(Image.open(arquivo).convert("RGB"), dtype=float)
        em_memoria[z, x, y] = cor[..., 0] * 256 + cor[..., 1] + cor[..., 2] / 256 - 32768
    return em_memoria[z, x, y]


def altitude(lat, lon, z: int, mar=False) -> np.ndarray:
    """Altitude em metros; o mar conta como zero, a não ser que se peça a profundidade."""
    lat, lon = np.broadcast_arrays(np.asarray(lat, float), np.asarray(lon, float))
    n = 2**z * 256
    px = ((lon + 180) / 360 * n).astype(int)
    py = ((1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * n).astype(int)
    saida = np.zeros(lat.shape)
    for x, y in sorted(set(zip((px // 256).ravel(), (py // 256).ravel(), strict=True))):
        aqui = (px // 256 == x) & (py // 256 == y)
        saida[aqui] = ladrilho(z, int(x), int(y))[py[aqui] % 256, px[aqui] % 256]
    return saida if mar else np.maximum(saida, 0)


def panorama(lat, lon, azimutes, faixas_km, z, olho=20):
    """O que se vê de um ponto: o maior ângulo de elevação em cada faixa de distância."""
    az = np.radians(np.linspace(*azimutes, LARGURA + 1))[:, None]
    h0 = float(altitude(lat, lon, z)) + olho
    perfis = []
    for perto, longe in faixas_km:
        d = np.arange(perto * 1000, longe * 1000, 15)[None, :]
        la = lat + np.degrees(d * np.cos(az) / 6_371_000)
        lo = lon + np.degrees(d * np.sin(az) / 6_371_000 / math.cos(math.radians(lat)))
        perfis.append(((altitude(la, lo, z) - h0 - d**2 / (2 * RAIO_DA_TERRA)) / d).max(axis=1))
    return perfis


def americas():
    """As Américas vistas do Pacífico, do Alasca (esquerda) à Terra do Fogo (direita)."""
    lats = np.linspace(71.5, -56, LARGURA + 1)
    lons = np.arange(-169, -34, 0.06)
    h = altitude(lats[:, None], lons[None, :], 4)
    # Ficam de fora o Havaí e a Groenlândia.
    h[(lats[:, None] < 50) & (lons[None, :] < -130)] = 0
    h[(lats[:, None] > 58) & (lons[None, :] > -60)] = 0
    tudo, costa, encosta, perto = (np.zeros(len(lats)) for _ in range(4))
    for i, lat in enumerate(lats):
        km = 111.2 * math.cos(math.radians(lat)) * 0.06
        terra = np.flatnonzero(h[i] > 0)
        if not len(terra):
            continue
        faixa = h[i, terra[0] :]
        tudo[i] = faixa.max()
        costa[i] = faixa[: int(900 / km)].max()
        encosta[i] = np.percentile(faixa[: int(700 / km)], 72)
        perto[i] = faixa[: int(130 / km)].max() * 0.45
    # Nesta escala cada pico vira um espinho: fica o contorno da cordilheira.
    return [envolver(p, n) for p, n in ((tudo, 25), (costa, 13), (encosta, 25), (perto, 31))]


def dentro_de(malha, lats, lons) -> np.ndarray:
    """Quais pontos da grade ficam dentro da fronteira do IBGE, como "paises/BR"."""
    arquivo = pasta / f"{malha.replace('/', '-')}.json"
    if not arquivo.exists():
        arquivo.write_bytes(cliente.obter(FRONTEIRA.format(malha)))
    mapa = Image.new("1", (len(lons), len(lats)))
    por_lon = (len(lons) - 1) / (lons[-1] - lons[0])
    por_lat = (len(lats) - 1) / (lats[-1] - lats[0])
    for feicao in json.loads(arquivo.read_bytes())["features"]:
        forma = feicao["geometry"]
        poligonos = forma["coordinates"]
        for poligono in poligonos if forma["type"] == "MultiPolygon" else [poligonos]:
            ImageDraw.Draw(mapa).polygon(
                [((x - lons[0]) * por_lon, (y - lats[0]) * por_lat) for x, y in poligono[0]], fill=1
            )
    return np.asarray(mapa)


def corte(h, dentro, percentis=(99, 85, 50), janelas=(27, 23, 31, 45)):
    """Um lugar de ponta a ponta: em cada linha, o ponto mais alto e três níveis abaixo dele."""
    perfis = np.zeros((4, len(h)))
    for i in range(len(h)):
        if dentro[i].any():
            faixa = h[i][dentro[i]]
            perfis[:, i] = faixa.max(), *np.percentile(faixa, percentis)
    return [alisar(envolver(p, n), 3 * n) for p, n in zip(perfis, janelas, strict=True)]


def brasil():
    """O Brasil visto do oeste, de Roraima (esquerda) ao Chuí (direita)."""
    lats = np.linspace(6.2, -34.2, LARGURA + 1)
    lons = np.arange(-74.2, -34.2, 0.025)
    h = altitude(lats[:, None], lons[None, :], 6)
    return corte(h, dentro_de("paises/BR", lats, lons))


def minas_inteira():
    """Minas vista do oeste, do Peruaçu (esquerda) à Mantiqueira (direita)."""
    lats = np.linspace(-13.9, -23.3, LARGURA + 1)
    lons = np.arange(-51.2, -39.7, 0.006)
    h = altitude(lats[:, None], lons[None, :], 8)
    return corte(h, dentro_de("estados/31", lats, lons), (98, 80, 45), (17, 13, 21, 31))


def europa():
    """A Europa vista do sul, de Portugal (esquerda) aos Urais (direita)."""
    lons = np.linspace(-11, 62, LARGURA + 1)[:, None]
    lats = np.arange(34, 70, 0.04)[None, :]
    # O limite sul deixa de fora o norte da África e a Turquia.
    sul = np.interp(
        lons,
        [-11, -1.5, -1, 11.5, 12.5, 26, 26.5, 30, 62],
        [36, 36, 37.6] + [37.6, 34.5, 34.5, 40.5, 41.7, 41.7],
    )
    terra = (lats > sul) & ~((lons > 51) & (lats < 50))
    return corte(altitude(lats, lons, 5), terra, (97, 82, 55), (11, 9, 15, 25))


def asia():
    """A Ásia vista do Índico, da Turquia (esquerda) ao Japão (direita)."""
    lons = np.linspace(26, 148, LARGURA + 1)[:, None]
    lats = np.arange(-10, 60, 0.06)[None, :]
    # Ficam de fora a África, a Europa e a Nova Guiné.
    terra = (lats > np.interp(lons, [26, 34, 44, 52, 53], [36, 28, 12.6, 12.6, -10])) & (
        (lons > 60) | (lats < 41.5)
    )
    terra &= ~((lons > 128) & (lats < 5))
    return corte(altitude(lats, lons, 5), terra, (97, 82, 55), (11, 9, 15, 25))


def africa():
    """A África vista do Atlântico, do Atlas (esquerda) ao Cabo (direita)."""
    lats = np.linspace(38.5, -36, LARGURA + 1)[:, None]
    lons = np.arange(-18, 52, 0.06)[None, :]
    # Ficam de fora a Europa, a Arábia e Madagascar.
    leste = np.interp(
        lats,
        [-36, -11, -10, 11.8, 12.5, 30, 31.5, 33, 34],
        [42, 42, 52, 52, 43.2, 32.5, 32.5, 25, 12],
    )
    terra = (lons < leste) & (
        lats < np.interp(lons, [-18, -1.5, 0, 12], [35.95, 35.95, 37.6, 37.6])
    )
    return corte(altitude(lats, lons, 5), terra, (97, 82, 55), (11, 9, 15, 25))


def oceanos():
    """O fundo do mar numa volta ao mundo: Índico, Pacífico e Atlântico, entre 30° S e 22° N."""
    lons = (np.linspace(30, 390, LARGURA + 1)[:, None] + 180) % 360 - 180
    h = altitude(np.arange(-30, 22, 0.2)[None, :], lons, 3, mar=True)
    todos = np.ones(h.shape, dtype=bool)
    # O zero do desenho fica a 7 km de profundidade.
    return corte(h + 7000, todos, (90, 60, 20), (13, 11, 11, 11))


def alisar(v, n):
    if n < 2:
        return v
    janela = np.hanning(n + 2)[1:-1]
    return np.convolve(np.pad(v, n // 2, mode="edge"), janela / janela.sum(), "same")[
        n // 2 : n // 2 + len(v)
    ]


def envolver(v, n):
    """O contorno por cima: em cada ponto, o maior valor da vizinhança, alisado."""
    vizinhos = np.lib.stride_tricks.sliding_window_view(np.pad(v, n // 2, mode="edge"), n)
    return alisar(vizinhos.max(axis=1), n)


def simplificar(pontos, tolerancia):
    """Douglas-Peucker."""
    fica, pilha = {0, len(pontos) - 1}, [(0, len(pontos) - 1)]
    while pilha:
        a, b = pilha.pop()
        if b - a < 2:
            continue
        x, y = pontos[a:b, 0], pontos[a:b, 1]
        (xa, ya), (xb, yb) = pontos[a], pontos[b]
        desvio = np.abs(y - (ya + (yb - ya) * (x - xa) / (xb - xa)))
        c = int(desvio.argmax())
        if desvio[c] > tolerancia:
            fica.add(a + c)
            pilha += [(a, a + c), (a + c, b)]
    return pontos[sorted(fica)]


def tracos(perfis, topo, base, suavidade=(5, 3, 5, 9), minimo=None):
    """Do perfil ao desenho: o ponto mais alto fica em `topo`; o mais baixo da frente, em `base`."""
    perfis = [alisar(p, n) for p, n in zip(perfis, suavidade, strict=True)]
    alto = max(p.max() for p in perfis)
    baixo = perfis[-1].min() if minimo is None else minimo
    saida = {}
    for nome, perfil in zip(CAMADAS, perfis, strict=True):
        y = np.clip(base - (perfil - baixo) / (alto - baixo) * (base - topo), 0, ALTURA)
        pontos = simplificar(np.column_stack([np.arange(LARGURA + 1), y]), 1.2)
        linha = " ".join(f"{x:.0f} {v:.0f}" for x, v in pontos)
        saida[nome] = f"M0 {ALTURA} L{linha} L{LARGURA} {ALTURA}Z"
    return saida


relevos = json.loads(SAIDA.read_text("utf-8")) if SAIDA.exists() else {}

# Pico da Bandeira e a serra do Caparaó, vistos do lado mineiro, perto de Manhumirim.
minas = panorama(-20.40, -41.99, (60, 128), [(18.5, 45), (12, 18.5), (6, 12), (1.5, 6)], 12, 60)
relevos["mg"] = tracos(minas, 20, 370)

relevos["br"] = tracos(brasil(), 20, 370, (1, 1, 1, 1), minimo=0)

# Corcovado, com o Pão de Açúcar à esquerda e a Tijuca à direita, visto de Niterói.
rio = panorama(-22.906, -43.115, (196, 276), [(13.5, 30), (9, 13.5), (5.2, 9), (3.2, 5.2)], 13)
relevos["rio"] = tracos(rio, 20, 360, (3, 1, 3, 5), minimo=0)

relevos["mundo"] = tracos(americas(), 20, 385, (1, 1, 1, 1), minimo=0)

# Os escondidos, que aparecem com um duplo clique no nome do lugar.

# Serra da Piedade, vista de Caeté.
piedade = panorama(-19.888, -43.672, (-42, 36), [(9, 30), (5.5, 9), (3.5, 5.5), (1.8, 3.5)], 13, 40)
relevos["piedade"] = tracos(piedade, 20, 370)

relevos["minas"] = tracos(minas_inteira(), 20, 370, (1, 1, 1, 1), minimo=0)
relevos["europa"] = tracos(europa(), 20, 385, (1, 1, 1, 1), minimo=0)
relevos["asia"] = tracos(asia(), 20, 385, (1, 1, 1, 1), minimo=0)
relevos["africa"] = tracos(africa(), 20, 385, (1, 1, 1, 1), minimo=0)
relevos["oceanos"] = tracos(oceanos(), 20, 400, (1, 1, 1, 1), minimo=0)

SAIDA.write_text(json.dumps(relevos, indent=2) + "\n", "utf-8", newline="\n")
