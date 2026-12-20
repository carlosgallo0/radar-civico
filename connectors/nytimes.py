"""The New York Times: o RSS oficial do Mundo, com a marca de quem também está na capa.

Os termos do RSS (docs/decisoes/0017-new-york-times.md) pedem o texto sem mudança: a linha fina
vai inteira, sem o corte dos outros feeds. Os nomes que o próprio jornal marca em cada notícia
(pessoas, lugares, organizações) servem só para escolher as principais, em pipeline/principais.py.
"""

import re
import unicodedata
from datetime import UTC, datetime, timedelta

import feedparser

from connectors.base import Item, RawItem, url_canonica
from connectors.feeds import FeedSuspeito, texto_limpo
from connectors.http import ClienteEducado

MUNDO = "https://rss.nytimes.com/services/xml/rss/nyt/World.xml"
CAPA = "https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml"
# Depois disso, a notícia sai do site e do banco.
PRAZO = timedelta(hours=48)

_MARCAS = ("/nyt_per", "/nyt_geo", "/nyt_org")


def sem_acento(texto: str) -> str:
    decomposto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in decomposto if unicodedata.category(c) != "Mn").lower()


def nomes(entrada: feedparser.FeedParserDict) -> list[str]:
    """ "Eisenkot, Gadi" vira "eisenkot"; "Beirut (Lebanon)", "beirut"."""
    achados = set()
    for marca in entrada.get("tags", []):
        tipo = marca.get("scheme") or ""
        if marca.get("term") and tipo.endswith(_MARCAS):
            nome = re.sub(r"\s*\(.*?\)", "", marca.term)
            achados.add(sem_acento(nome.split(",")[0] if tipo.endswith("/nyt_per") else nome))
    return sorted(achados - {""})


class ConectorNytimes:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        since = max(since, datetime.now(UTC) - PRAZO)
        mundo, capa = (self._ler(feed) for feed in (MUNDO, CAPA))
        na_capa = {url_canonica(e.link) for e in capa}
        encontrados: dict[str, RawItem] = {}
        for entrada in mundo:
            publicado_em = datetime(*entrada.published_parsed[:6], tzinfo=UTC)
            if publicado_em < since:
                continue
            url = url_canonica(entrada.link)
            encontrados.setdefault(
                url,
                RawItem(
                    source_id=self.name,
                    url=url,
                    payload={
                        "titulo": texto_limpo(entrada.title),
                        "linha_fina": texto_limpo(entrada.get("summary")),
                        "publicado_em": publicado_em.isoformat(),
                        "na_capa": url in na_capa,
                        "nomes": nomes(entrada),
                    },
                ),
            )
        return list(encontrados.values())

    def _ler(self, feed: str) -> list[feedparser.FeedParserDict]:
        entradas = [
            e
            for e in feedparser.parse(self._cliente.obter(feed)).entries
            if e.get("link") and e.get("title") and e.get("published_parsed")
        ]
        if not entradas:
            raise FeedSuspeito(f"Nenhuma notícia em {feed}")
        mais_nova = max(datetime(*e.published_parsed[:6], tzinfo=UTC) for e in entradas)
        if mais_nova < datetime.now(UTC) - PRAZO:
            raise FeedSuspeito(f"Notícia mais recente de {feed} é de {mais_nova:%d/%m/%Y}")
        return entradas

    def parse(self, raw: RawItem) -> list[Item]:
        return [
            Item(
                source_id=raw.source_id,
                tipo="noticia",
                titulo=raw.payload["titulo"],
                linha_fina=raw.payload["linha_fina"],
                url=raw.url,
                publicado_em=raw.payload["publicado_em"],
            )
        ]
