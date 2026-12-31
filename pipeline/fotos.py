"""Baixa e reduz as fotos citadas em radar.json, para o site servir só miniaturas.

O banco guarda o endereço; a miniatura, sem cor, nasce na montagem do site e vai embora quando o
item sai dele. Foto que falha não derruba nada: o site usa uma geral no lugar.
"""

import hashlib
import io
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from PIL import Image, ImageOps

from connectors.http import ClienteEducado
from pipeline import cartazes
from pipeline.exportar import BRASILIA, DESTINO

PASTA = Path(__file__).parent.parent / "site" / "public" / "fotos" / "itens"
DEITADA = (480, 360)
EM_PE = (360, 480)
TEMPO_MAXIMO = 300  # segundos, porque os minutos do GitHub são contados; o resto fica para depois
FALHAS_SEGUIDAS = 4  # depois disso, deixa a fonte em paz
PARTES = ("noticias", "eventos", "filmes", "vereadores")


def nome(url: str) -> str:
    return hashlib.sha256(url.encode()).hexdigest()[:16]


def reduzir(conteudo: bytes) -> bytes:
    """Recorta e tira a cor: quem dá a cor, a do eixo, é o site."""
    with Image.open(io.BytesIO(conteudo), formats=("JPEG", "PNG", "WEBP", "GIF")) as aberta:
        aberta.draft("L", (EM_PE[1] * 2, EM_PE[1] * 2))
        imagem = ImageOps.exif_transpose(aberta)
        if imagem.mode in ("RGBA", "LA", "P"):
            fundo = Image.new("RGBA", imagem.size, "white")
            fundo.alpha_composite(imagem.convert("RGBA"))
            imagem = fundo
        # Em pé (cartaz, retrato), o assunto costuma estar na metade de cima.
        tamanho, centro = (
            (EM_PE, (0.5, 0.25)) if imagem.height > imagem.width else (DEITADA, (0.5, 0.5))
        )
        imagem = ImageOps.fit(imagem.convert("L"), tamanho, centering=centro)
    saida = io.BytesIO()
    ImageOps.autocontrast(imagem, cutoff=0.5).save(saida, "WEBP", quality=62)
    return saida.getvalue()


def so_converter(conteudo: bytes) -> bytes:
    """O cartaz inteiro e em cores: o TMDB não quer versões dele. O corte e a cor são do CSS."""
    saida = io.BytesIO()
    with Image.open(io.BytesIO(conteudo), formats=("JPEG", "PNG", "WEBP")) as imagem:
        imagem.convert("RGB").save(saida, "WEBP", quality=72)
    return saida.getvalue()


def baixar(urls: list[str], pasta: Path, cliente: ClienteEducado, ate: float) -> None:
    """As fotos de um mesmo servidor, uma de cada vez."""
    falhas = 0
    for url in urls:
        if time.monotonic() > ate or falhas >= FALHAS_SEGUIDAS:
            return
        try:
            tratar = so_converter if url.startswith(cartazes.IMAGENS) else reduzir
            miniatura = tratar(cliente.obter(url))
        except Exception as erro:  # rede, robots.txt, arquivo que não é imagem…
            falhas += 1
            print(f"Sem foto: {url} ({type(erro).__name__}: {erro})")
        else:
            falhas = 0
            (pasta / f"{nome(url)}.webp").write_bytes(miniatura)


def preparar(dados: dict[str, Any], pasta: Path, criar_cliente=ClienteEducado) -> None:
    """Troca o endereço da foto de cada item pelo nome da miniatura, ou por nada."""
    pasta.mkdir(parents=True, exist_ok=True)
    itens = [item for parte in PARTES for item in dados.get(parte) or [] if item.get("foto")]
    # Os deputados e senadores ficam dentro de cada casa.
    itens += [
        pessoa
        for casa in (dados.get("parlamentos") or {}).values()
        for pessoa in casa["membros"]
        if pessoa.get("foto")
    ]
    pedidas = {nome(item["foto"]): item["foto"] for item in itens}
    prontas = {arquivo.stem for arquivo in pasta.glob("*.webp")}

    por_servidor: dict[str, list[str]] = {}
    for chave, url in pedidas.items():
        if chave not in prontas:
            por_servidor.setdefault(urlsplit(url).netloc, []).append(url)
    if por_servidor:
        ate = time.monotonic() + TEMPO_MAXIMO
        with ThreadPoolExecutor(len(por_servidor)) as fila:
            for urls in por_servidor.values():
                fila.submit(baixar, urls, pasta, criar_cliente(), ate)

    prontas = {arquivo.stem for arquivo in pasta.glob("*.webp")}
    for item in itens:
        chave = nome(item["foto"])
        item["foto"] = chave if chave in prontas else None
    for sobra in prontas - pedidas.keys():
        (pasta / f"{sobra}.webp").unlink()
    print(f"{len(pedidas.keys() & prontas)} de {len(pedidas)} fotos prontas")


if __name__ == "__main__":
    dados = json.loads(DESTINO.read_text(encoding="utf-8"))
    if token := os.environ.get("TMDB_TOKEN"):
        PASTA.mkdir(parents=True, exist_ok=True)
        hoje = datetime.now(BRASILIA).date()
        # Uma API oficial aguenta pausas mais curtas que as de um site.
        cliente = ClienteEducado(pausa=0.5)
        cartazes.preencher(dados, PASTA / "cartazes.json", cliente, token, hoje)
        try:
            cartazes.notas_do_imdb(dados, cliente)
        except Exception as erro:  # sem nota, o site segue igual
            print(f"IMDb: sem notas ({type(erro).__name__}: {erro})")
    preparar(dados, PASTA)
    DESTINO.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8", newline="\n")
