"""Filmes em cartaz nos cinemas independentes de BH, cada um lido do próprio site."""

import re
from collections.abc import Iterator
from datetime import datetime
from typing import Any
from urllib.parse import urlencode

from selectolax.lexbor import LexborHTMLParser as HTMLParser

from connectors.base import Item, RawItem
from connectors.cineart import BRASILIA, CartazMudou, semana_de_cinema
from connectors.feeds import texto_limpo
from connectors.http import ClienteEducado
from connectors.imagens import foto_do_bloco

BELAS_ARTES = "https://www.belasartescine.com.br/"
MINAS = "https://minastenisclube.com.br/cultura/cinema/"

_MENORES = re.compile(r"para menores de (\d+)", re.I)
_PEQUENAS = re.compile(r"(?<=\s)(?:A|As|O|Os|E|De|Da|Das|Do|Dos|Em|Na|No|Que)(?=\s)")


class ConectorCinema:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente
        self._pagina, self._ler = CINEMAS[name]

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: o cartaz é sempre o de agora.
        pagina = self._cliente.obter(self._pagina).decode("utf-8", "replace")
        filmes = dict(self._ler(HTMLParser(pagina)))
        if not filmes:
            raise CartazMudou("Nenhum filme em cartaz")
        # A semana faz o filme ser gravado de novo enquanto continuar em cartaz.
        semana = semana_de_cinema(datetime.now(BRASILIA).date()).isoformat()
        return [
            RawItem(
                source_id=self.name,
                url=url,
                payload={"classificacao": None, "estreia": None, **filme, "semana": semana},
            )
            for url, filme in filmes.items()
        ]

    def parse(self, raw: RawItem) -> list[Item]:
        return [
            Item(
                source_id=raw.source_id,
                tipo="evento",
                titulo=raw.payload["titulo"],
                linha_fina=raw.payload["genero"],
                url=raw.url,
            )
        ]


def ler_belas_artes(html: HTMLParser) -> Iterator[tuple[str, dict[str, Any]]]:
    """Cada filme é um h3 seguido de parágrafos soltos; o que tem a duração fecha o filme."""
    titulo = classificacao = None
    for no in html.css("h3, p"):
        texto = texto_limpo(no.text()) or ""
        if no.tag == "h3":
            titulo, classificacao = _PEQUENAS.sub(lambda m: m[0].lower(), texto), None
        elif achado := _MENORES.search(texto):
            classificacao = achado[1]
        elif re.search(r"\blivre\b", texto, re.I) and "Dur:" not in texto:
            classificacao = "L"
        if titulo and (ficha := re.search(r"\((\d{4})\)\s*\|\s*(.+?)\s*-\s*Dur:", texto)):
            # Os filmes não têm página própria: o endereço só precisa ser único.
            endereco = f"{BELAS_ARTES}?{urlencode({'filme': _slug(titulo)})}"
            yield (
                endereco,
                {
                    "titulo": titulo,
                    "genero": ficha[2],
                    "classificacao": classificacao,
                    "ano": int(ficha[1]),
                },
            )
            titulo = None


def ler_minas(html: HTMLParser) -> Iterator[tuple[str, dict[str, Any]]]:
    for filme in html.css(".programacao-swiper .filme-item"):
        link, titulo = filme.css_first("a.filme-link"), filme.css_first(".filme-titulo")
        genero = filme.css_first(".genero")
        if link and titulo and link.attributes.get("href"):
            yield (
                link.attributes["href"],
                {
                    "titulo": re.sub(r"(\w)- ", r"\1 - ", texto_limpo(titulo.text())),
                    "genero": texto_limpo(genero.text()).replace("/", ", ") if genero else None,
                    **foto_do_bloco(filme, ".filme-poster img", MINAS),
                },
            )


def _slug(titulo: str) -> str:
    return re.sub(r"\W+", "-", titulo.lower()).strip("-")


CINEMAS = {
    "belas_artes": (BELAS_ARTES, ler_belas_artes),
    "cinema_minas": (MINAS, ler_minas),
}
