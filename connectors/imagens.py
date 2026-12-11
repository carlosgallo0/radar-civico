"""Endereço e crédito da foto de cada item. Quem baixa e reduz a foto é pipeline/fotos.py."""

import re
from collections.abc import Callable
from typing import Any
from urllib.parse import urljoin

import feedparser
from selectolax.lexbor import LexborNode as Node

from connectors.feeds import texto_limpo

LIMITE_CREDITO = 90

Foto = dict[str, str | None]


def foto(endereco: str | None, base: str, credito: str | None = None) -> Foto:
    """Os campos `foto` e `foto_credito` do item; nada, se não houver endereço que sirva."""
    if not endereco or endereco.startswith("data:"):
        return {}
    url = urljoin(base, endereco.strip())
    if not url.startswith(("https://", "http://")):
        return {}
    credito = re.sub(r"^(?:foto|cr[ée]ditos?)\s*:\s*", "", credito or "", flags=re.I)
    return {"foto": url, "foto_credito": texto_limpo(credito, LIMITE_CREDITO)}


def foto_do_bloco(bloco: Node, seletor: str, base: str) -> Foto:
    img = bloco.css_first(seletor)
    if img is None:
        return {}
    a = img.attributes
    # Com carregamento tardio, o endereço de verdade fica em data-src.
    return foto(a.get("data-src") or a.get("src"), base, _se_for_credito(a.get("title")))


def _se_for_credito(texto: str | None) -> str | None:
    return texto if re.match(r"\s*(?:foto|cr[ée]dito)", texto or "", re.I) else None


def da_agencia_minas(entrada: feedparser.FeedParserDict) -> Foto:
    midia = next((m for m in entrada.get("media_content", []) if m.get("url")), None)
    if midia is None:
        return {}
    corpo = " ".join(c.get("value", "") for c in entrada.get("content", []))
    achado = re.search(r"Cr[ée]dito:\s*([^<]{3,80})", corpo)
    return foto(midia["url"], entrada.link, (achado and achado[1]) or "Agência Minas")


def da_agencia_brasil(entrada: feedparser.FeedParserDict) -> Foto:
    """Só foto assinada pela própria agência: as de parceiras, como a Reuters, têm dono."""
    for img in re.findall(r"<img\b[^>]*>", entrada.get("summary", "")):
        atributos = dict(re.findall(r'(\w+)="([^"]*)"', img))
        credito, endereco = atributos.get("title", ""), atributos.get("src", "")
        if credito.endswith("/Agência Brasil") and "loading" not in endereco:
            return foto(endereco.replace("&amp;", "&"), entrada.link, credito)
    return {}


# Só as fontes que autorizam o uso, com crédito. Ver docs/decisoes/0006-fotos-dos-itens.md.
LEITORES: dict[str, Callable[[Any], Foto]] = {
    "agencia_minas": da_agencia_minas,
    "agencia_brasil": da_agencia_brasil,
}
