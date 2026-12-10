"""Filmes em cartaz na Grande BH, pela rede Cineart.

Interessa o que está passando, não onde: os cinemas e os horários são descartados.
"""

import html
import json
import re
from datetime import date, datetime, timedelta, timezone

from selectolax.lexbor import LexborHTMLParser as HTMLParser

from connectors.base import Item, RawItem
from connectors.feeds import texto_limpo
from connectors.http import ClienteEducado

SITE = "https://cineart.com.br"
BRASILIA = timezone(timedelta(hours=-3))
CIDADES = {"Belo Horizonte", "Contagem", "Betim"}

_SESSAO = re.compile(
    r'\{"MOVIEID":(\d+),"CIDADE":("(?:[^"\\]|\\.)*"),"CINEMA":"(?:[^"\\]|\\.)*",'
    r'"TITULO":("(?:[^"\\]|\\.)*")'
)


class CartazMudou(Exception):
    """A página respondeu, mas sem filmes legíveis: provavelmente mudou de formato."""


class ConectorCineart:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: o cartaz é sempre o de agora.
        filmes = ler_cartaz(self._pagina("em-cartaz"))
        if not filmes:
            raise CartazMudou("Nenhum filme em cartaz")
        estreias = ler_estreias(self._pagina("em-breve"))
        semana = semana_de_cinema(datetime.now(BRASILIA).date()).isoformat()
        return [
            RawItem(
                source_id=self.name,
                url=f"{SITE}/filme/{numero}",
                # A semana faz o filme ser gravado de novo enquanto continuar em cartaz.
                payload={**filme, "estreia": estreias.get(numero), "semana": semana},
            )
            for numero, filme in filmes.items()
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

    def _pagina(self, caminho: str) -> str:
        return self._cliente.obter(f"{SITE}/{caminho}").decode("utf-8", "replace")


def semana_de_cinema(hoje: date) -> date:
    """A programação muda às quintas: devolve a quinta mais recente."""
    return hoje - timedelta(days=(hoje.weekday() - 3) % 7)


def ler_cartaz(pagina: str) -> dict[str, dict]:
    """Só filmes com sessão na Grande BH. O título da lista vem cortado; o das sessões, inteiro."""
    titulos = {}
    for numero, cidade, titulo in _SESSAO.findall(html.unescape(pagina)):
        if json.loads(cidade) in CIDADES:
            titulos[numero] = texto_limpo(json.loads(titulo))
    filmes = {}
    for bloco in HTMLParser(pagina).css(".bloco-filme"):
        numero = _numero(bloco)
        if numero in titulos:
            filmes[numero] = {
                "titulo": titulos[numero],
                "genero": _texto(bloco, ".genero"),
                "classificacao": _texto(bloco, ".class-filme"),
            }
    return filmes


def ler_estreias(pagina: str) -> dict[str, str]:
    """Número do filme → dia da estreia, para os que ainda estão em pré-venda."""
    estreias = {}
    for bloco in HTMLParser(pagina).css(".bloco-filme"):
        numero, dia = _numero(bloco), _texto(bloco, ".data")
        if numero and dia and re.fullmatch(r"\d{2}/\d{2}/\d{4}", dia):
            estreias[numero] = datetime.strptime(dia, "%d/%m/%Y").date().isoformat()
    return estreias


def _numero(bloco) -> str | None:
    link = bloco.css_first("a[href*='/filme/']")
    achado = re.search(r"/filme/(\d+)", link.attributes.get("href") or "") if link else None
    return achado[1] if achado else None


def _texto(bloco, seletor: str) -> str | None:
    achado = bloco.css_first(seletor)
    return texto_limpo(achado.text()) if achado else None
