"""The New York Times: o RSS oficial do Mundo e o da capa, com as etiquetas do próprio jornal.

Os termos do RSS (docs/decisoes/0017-new-york-times.md) pedem o texto sem mudança: a linha fina
vai inteira, sem o corte dos outros feeds. As etiquetas (assunto, pessoas, lugares, organizações)
dizem o eixo e os épicos de cada notícia, em pipeline/etiquetas.py.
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
# Os dois feeds mudam o dia inteiro: sem novidade há mais que isso, algo quebrou.
PARADO = timedelta(hours=48)


def _sem_acento(texto: str) -> str:
    decomposto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in decomposto if unicodedata.category(c) != "Mn").lower()


def _marcas(entrada: feedparser.FeedParserDict, tipo: str) -> list[str]:
    return [
        m.term
        for m in entrada.get("tags", [])
        if m.get("term") and (m.get("scheme") or "").endswith(f"/{tipo}")
    ]


def etiquetas(entrada: feedparser.FeedParserDict) -> list[str]:
    """Os assuntos, na ordem do jornal, sem as marcas internas ("vis-photo")."""
    return [m for m in _marcas(entrada, "des") if not re.match(r"internal-|vis-|your-feed", m)]


def nomes(entrada: feedparser.FeedParserDict) -> list[str]:
    """ "Trump, Donald J" vira "trump" e "donald trump"; "Beirut (Lebanon)", "beirut"."""
    achados = set()
    for tipo in ("nyt_geo", "nyt_org"):
        achados |= {re.sub(r"\s*\(.*?\)", "", m) for m in _marcas(entrada, tipo)}
    for pessoa in _marcas(entrada, "nyt_per"):
        sobrenome, _, resto = re.sub(r"\s*\(.*?\)", "", pessoa).partition(", ")
        achados |= {sobrenome, " ".join([*resto.split()[:1], sobrenome])}
    return sorted({_sem_acento(a) for a in achados} - {""})


class ConectorNytimes:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        """O feed inteiro, de uns quatro dias, sem olhar `since`: o jornal muda as etiquetas depois
        de publicar, e o banco não repete o que já tem."""
        encontrados: dict[str, RawItem] = {}
        for entrada in [*self._ler(MUNDO), *self._ler(CAPA)]:
            publicado_em = datetime(*entrada.published_parsed[:6], tzinfo=UTC)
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
                        "etiquetas": etiquetas(entrada),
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
        if mais_nova < datetime.now(UTC) - PARADO:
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
