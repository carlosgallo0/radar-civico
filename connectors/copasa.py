"""Nível dos reservatórios do Sistema Paraopeba, que abastece a Grande BH (Copasa).

A página publica uma tabela com os três últimos dias: o sistema inteiro e cada reservatório
(Rio Manso, Serra Azul e Vargem das Flores). O dia vem sem o ano ("21/Dezembro").
A Copasa não tem robots.txt.
"""

import re
from datetime import date, datetime
from html import unescape
from typing import Any

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado
from connectors.leis import BRASILIA

PAGINA = (
    "https://www.copasa.com.br/wps/portal/internet/abastecimento-de-agua/nivel-dos-reservatorios"
)
SISTEMA = "Sistema Paraopeba"
MESES = (
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
)  # fmt: skip
_TABELA = re.compile(
    r"<h2[^>]*>\s*N[íi]vel dos reservat[óo]rios do Sistema Paraopeba\s*</h2>\s*<table.*?</table>",
    flags=re.I | re.S,
)
_DIA = re.compile(r"(\d{1,2})/(\w+)")
_NIVEL = re.compile(r"(\d{1,3}(?:,\d+)?)\s*%")


class TabelaMudou(Exception):
    """A página respondeu, mas sem a tabela dos reservatórios de sempre."""


class ConectorCopasa:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: só interessa o nível de agora.
        html = self._cliente.obter(PAGINA).decode("utf-8", "replace")
        dias = ler_tabela(html, datetime.now(BRASILIA).date())
        payload = {"indicador": "reservatorios", **dias[-1], "dias": dias}
        return [RawItem(source_id=self.name, url=PAGINA, payload=payload)]

    def parse(self, raw: RawItem) -> list[Item]:
        return [
            Item(
                source_id=raw.source_id,
                tipo="indicador",
                titulo="Nível dos reservatórios do Sistema Paraopeba",
                url=raw.url,
            )
        ]


def texto(celula: str) -> str:
    sem_tags = unescape(re.sub(r"<[^>]+>", " ", celula))
    return " ".join("".join(c for c in sem_tags if c.isprintable() or c.isspace()).split())


def quando(rotulo: str, hoje: date) -> date:
    """A data de "21/Dezembro": no ano de hoje ou no anterior (em 1º de janeiro, o 31/Dezembro)."""
    achado = _DIA.search(rotulo)
    if not achado or achado[2].lower() not in MESES:
        raise TabelaMudou(f"Dia ilegível: {rotulo!r}")
    dia = date(hoje.year, MESES.index(achado[2].lower()) + 1, int(achado[1]))
    return dia if dia <= hoje else dia.replace(year=hoje.year - 1)


def ler_tabela(html: str, hoje: date) -> list[dict[str, Any]]:
    """Um registro por dia, do mais velho ao mais novo: o dia e o nível de cada reservatório."""
    tabela = _TABELA.search(html)
    if not tabela:
        raise TabelaMudou("A página não tem a tabela do Sistema Paraopeba")
    linhas = [
        [texto(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, flags=re.S)]
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", tabela[0], flags=re.S)
    ]
    if len(linhas) < 2 or len(linhas[0]) < 2:
        raise TabelaMudou("Tabela sem dias ou sem reservatórios")
    dias = [{"dia": quando(r, hoje).isoformat(), "niveis": {}} for r in linhas[0][1:]]
    for nome, *niveis in linhas[1:]:
        for dia, nivel in zip(dias, niveis, strict=False):
            if achado := _NIVEL.search(nivel):
                dia["niveis"][nome] = float(achado[1].replace(",", "."))
    dias = [d for d in dias if SISTEMA in d["niveis"]]
    if not dias:
        raise TabelaMudou(f"Nenhum dia com o nível do {SISTEMA}")
    return sorted(dias, key=lambda d: d["dia"])
