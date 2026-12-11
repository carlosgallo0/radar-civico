"""Senado: projetos apresentados nos últimos 7 dias, pelas páginas do portal.

A API de dados abertos (legis.senado.leg.br) recusa nossos acessos, até ao robots.txt; as
páginas de www25.senado.leg.br os permitem, com 10 s entre um e outro.
Ver docs/decisoes/0007-casas-legislativas.md.
"""

import re
from collections.abc import Iterator
from datetime import datetime

from selectolax.lexbor import LexborHTMLParser as HTMLParser
from selectolax.lexbor import LexborNode as Node

from connectors.base import Item, RawItem
from connectors.feeds import texto_limpo
from connectors.http import ClienteEducado
from connectors.leis import RespostaInesperada, criar_item, ler_autor, montar_texto

NOVAS = "https://www25.senado.leg.br/web/atividade/materias/-/materia/novas"
SIGLAS = ("PL", "PLP", "PEC")
MAXIMO_DE_PAGINAS = 10
MAXIMO_DE_AUTORES = 20


class ConectorSenado:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: a página já é só da última semana.
        # No recesso, a semana pode ficar vazia: não é erro.
        return [raw for sigla in SIGLAS for raw in self._novas(sigla)]

    def parse(self, raw: RawItem) -> list[Item]:
        return [criar_item(raw)]

    def _novas(self, sigla: str) -> Iterator[RawItem]:
        for pagina in range(1, MAXIMO_DE_PAGINAS + 1):
            url = f"{NOVAS}/t/{sigla}/o/TIPO_ANO_NUMERO_DESC/p/{pagina}"
            html = HTMLParser(self._cliente.obter(url).decode("utf-8", "replace"))
            if "nos últimos 7 dias" not in html.text():
                raise RespostaInesperada(f"A página de matérias novas mudou: {url}")
            for ficha in html.css(".sf-proposicoes-resultado dl"):
                yield self._materia(sigla, ficha)
            if not html.css_first(f'.pagination a[href$="/p/{pagina + 1}"]'):
                return

    def _materia(self, sigla: str, ficha: Node) -> RawItem:
        campos = {
            (rotulo.text(strip=True)).rstrip(":"): valor
            for rotulo, valor in zip(ficha.css("dt"), ficha.css("dd"), strict=False)
        }
        link = campos["Matéria"].css_first("a[href]")
        # Às vezes vem um complemento: "PL 4614/2019 (Substitutivo-CD)".
        achado = re.match(rf"{sigla} (\d+)/(\d{{4}})\b", link.text(strip=True)) if link else None
        if not achado:
            raise RespostaInesperada(f"Matéria ilegível: {ficha.text()[:100]}")
        numero, ano = achado.groups()
        autores = texto_limpo(campos["Autor"].text()) or ""
        return RawItem(
            source_id=self.name,
            url=link.attributes["href"],
            payload=montar_texto(
                sigla=sigla,
                numero=numero,
                ano=ano,
                ementa=campos["Ementa"].text(),
                data=datetime.strptime(campos["Data"].text(strip=True), "%d/%m/%Y").date(),
                autores=[ler_autor(a) for a in autores.split(", ")[:MAXIMO_DE_AUTORES] if a],
            ),
        )
