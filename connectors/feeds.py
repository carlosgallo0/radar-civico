"""Conector genérico de notícias: RSS/Atom e sitemap de notícias.

Guarda só título, linha fina, data, link e categorias, mais o endereço da foto quando a fonte
autoriza. Texto completo e autores, mesmo quando vêm no feed, são descartados.
"""

import html
import re
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from functools import partial
from urllib.parse import urlsplit

import feedparser
from defusedxml import ElementTree

from connectors.base import Item, RawItem, url_canonica
from connectors.http import ClienteEducado

LIMITE_LINHA_FINA = 400
LIMITE_CATEGORIAS = 10

_NS = {
    "s": "http://www.sitemaps.org/schemas/sitemap/0.9",
    "n": "http://www.google.com/schemas/sitemap-news/0.9",
}


class FeedSuspeito(Exception):
    """O feed respondeu, mas está vazio ou parado no tempo: provavelmente mudou de endereço."""


def texto_limpo(bruto: str | None, limite: int | None = None) -> str | None:
    if not bruto:
        return None
    # Espaço no lugar das tags separa parágrafos; desfazer entidades só depois evita que
    # um "&lt;" escapado vire tag.
    texto = html.unescape(re.sub(r"<[^>]+>", " ", bruto))
    texto = re.sub(r"\s+", " ", texto).strip()
    if limite and len(texto) > limite:
        texto = texto[:limite].rsplit(" ", 1)[0] + "…"
    return texto or None


def ler_rss(
    conteudo: bytes, ler_foto: Callable[[feedparser.FeedParserDict], dict] | None = None
) -> Iterator[dict]:
    for entrada in feedparser.parse(conteudo).entries:
        data = entrada.get("published_parsed") or entrada.get("updated_parsed")
        yield {
            "url": entrada.get("link"),
            "titulo": texto_limpo(entrada.get("title")),
            "linha_fina": texto_limpo(entrada.get("summary"), LIMITE_LINHA_FINA),
            "publicado_em": datetime(*data[:6], tzinfo=UTC) if data else None,
            "categorias": [t.term for t in entrada.get("tags", []) if t.get("term")],
            "foto": ler_foto(entrada) if ler_foto else {},
        }


def ler_sitemap(conteudo: bytes) -> Iterator[dict]:
    for pagina in ElementTree.fromstring(conteudo).findall("s:url", _NS):
        data = pagina.findtext("n:news/n:publication_date", None, _NS)
        publicado_em = datetime.fromisoformat(data.strip()) if data else None
        if publicado_em and publicado_em.tzinfo is None:
            publicado_em = publicado_em.replace(tzinfo=UTC)
        yield {
            "url": pagina.findtext("s:loc", None, _NS),
            "titulo": texto_limpo(pagina.findtext("n:news/n:title", None, _NS)),
            "linha_fina": None,
            "publicado_em": publicado_em,
            "categorias": [],
            "foto": {},
        }


class ConectorFeeds:
    def __init__(
        self,
        name: str,
        feeds: list[str],
        cliente: ClienteEducado,
        formato: str = "rss",
        secoes: list[str] | None = None,
        max_dias_sem_novidade: int = 7,
        ler_foto: Callable[[feedparser.FeedParserDict], dict] | None = None,
        sem_linha_fina: bool = False,
        pular_categorias: list[str] | None = None,
        pode_vir_vazio: bool = False,
    ):
        self.name = name
        self._feeds = feeds
        self._cliente = cliente
        self._ler = {"rss": partial(ler_rss, ler_foto=ler_foto), "sitemap": ler_sitemap}[formato]
        self._secoes = set(secoes or [])
        self._max_dias = max_dias_sem_novidade
        self._sem_linha_fina = sem_linha_fina
        self._pular = set(pular_categorias or [])
        self._pode_vir_vazio = pode_vir_vazio

    def fetch(self, since: datetime) -> list[RawItem]:
        encontrados: dict[str, RawItem] = {}
        for feed in self._feeds:
            conteudo = self._cliente.obter(feed)
            entradas = [e for e in self._ler(conteudo) if e["url"] and e["titulo"]]
            # Vazio só vale se for mesmo um feed: página de erro continua sendo erro.
            if not (self._pode_vir_vazio and not entradas and b"<rss" in conteudo[:1000]):
                self._conferir(feed, entradas)
            for entrada in entradas:
                if self._pular.intersection(entrada["categorias"]):
                    continue
                publicado_em = entrada["publicado_em"]
                if publicado_em and publicado_em < since:
                    continue
                url = url_canonica(entrada["url"])
                if self._secoes and not self._na_secao(url):
                    continue
                encontrados.setdefault(
                    url,
                    RawItem(
                        source_id=self.name,
                        url=url,
                        payload={
                            "titulo": entrada["titulo"],
                            "linha_fina": None if self._sem_linha_fina else entrada["linha_fina"],
                            "publicado_em": publicado_em.isoformat() if publicado_em else None,
                            "categorias": entrada["categorias"][:LIMITE_CATEGORIAS],
                            **entrada["foto"],
                        },
                    ),
                )
        return list(encontrados.values())

    def _na_secao(self, url: str) -> bool:
        """A seção é o começo do caminho: `politica` ou, mais fundo, `noticias/materias`."""
        caminho = urlsplit(url).path.strip("/")
        return any(caminho == s or caminho.startswith(f"{s}/") for s in self._secoes)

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

    def _conferir(self, feed: str, entradas: list[dict]) -> None:
        if not entradas:
            raise FeedSuspeito(f"Nenhuma notícia em {feed}")
        datas = [e["publicado_em"] for e in entradas if e["publicado_em"]]
        if datas and max(datas) < datetime.now(UTC) - timedelta(days=self._max_dias):
            raise FeedSuspeito(f"Notícia mais recente de {feed} é de {max(datas):%d/%m/%Y}")
