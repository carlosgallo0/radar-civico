"""Casas de show que publicam a própria agenda numa página só.

Cada casa é uma fonte com o seu leitor; todas guardam os mesmos campos da agenda da Prefeitura,
para o site tratar tudo igual.
"""

import re
from collections.abc import Callable
from datetime import datetime
from urllib.parse import urljoin

from selectolax.lexbor import LexborHTMLParser as HTMLParser
from selectolax.lexbor import LexborNode as Node

from connectors.base import Item, RawItem
from connectors.feeds import LIMITE_LINHA_FINA, texto_limpo
from connectors.http import ClienteEducado
from connectors.imagens import Foto, foto_do_bloco

_DIA_POR_EXTENSO = re.compile(r"(\d{1,2}) (\w+), (\d{4})")
_MESES = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]  # fmt: skip


class AgendaMudou(Exception):
    """A página respondeu, mas sem eventos legíveis: provavelmente mudou de formato."""


class ConectorCasa:
    def __init__(
        self,
        name: str,
        cliente: ClienteEducado,
        pagina: str,
        local: str,
        ler: Callable[[HTMLParser], list[dict]],
        foto: str | None = None,
        vazia: str | None = None,
    ):
        self.name = name
        self._cliente = cliente
        self._pagina = pagina
        self._local = local
        self._ler = ler
        # Onde está a foto na página do evento, quando a agenda não traz nenhuma.
        self._foto = foto
        # O que a casa escreve quando não tem nada marcado: aí a agenda vazia não é erro.
        self._vazia = vazia

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: interessa o que está na agenda agora.
        html = HTMLParser(self._cliente.obter(self._pagina).decode("utf-8", "replace"))
        eventos = self._ler(html)
        if not eventos and self._vazia and self._vazia in html.text():
            return []
        if not eventos:
            raise AgendaMudou(f"Nenhum evento em {self._pagina}")
        for e in eventos:
            e["link"] = urljoin(self._pagina, e["link"])
        if self._foto:
            fotos = {link: self._foto_da_pagina(link) for link in {e["link"] for e in eventos}}
            eventos = [{**e, **fotos[e["link"]]} for e in eventos]
        return [
            RawItem(
                source_id=self.name,
                # Um artista que volta outro dia tem o mesmo link: a data separa os dois.
                url=f"{e.pop('link')}#{e['inicio']}",
                payload={**e, "fim": e["inicio"], "local": self._local, "tipo": ""},
            )
            for e in eventos
        ]

    def _foto_da_pagina(self, link: str) -> Foto:
        try:
            pagina = self._cliente.obter(link).decode("utf-8", "replace")
        except Exception as erro:  # sem foto o evento ainda vale
            print(f"{self.name}: sem foto de {link} ({erro})")
            return {}
        corpo = HTMLParser(pagina).body
        return foto_do_bloco(corpo, self._foto, link) if corpo else {}

    def parse(self, raw: RawItem) -> list[Item]:
        return [
            Item(
                source_id=raw.source_id,
                tipo="evento",
                titulo=raw.payload["titulo"],
                linha_fina=raw.payload["descricao"],
                url=raw.url,
            )
        ]


def ler_clube_de_jazz(html: HTMLParser) -> list[dict]:
    eventos = []
    for show in html.css(".gig"):
        link, dia = show.css_first(".gig__nome a"), show.css_first("time[datetime]")
        categorias = (show.attributes.get("data-cats") or "").split()
        # "evento" é noite fechada, sem público.
        if link is None or dia is None or "evento" in categorias:
            continue
        detalhes = [_texto(show, ".gig__sub"), _texto(show, ".gig__tags")]
        eventos.append(
            {
                "titulo": texto_limpo(link.text()),
                "descricao": texto_limpo(" · ".join(filter(None, detalhes)), LIMITE_LINHA_FINA),
                "inicio": dia.attributes["datetime"][:10],
                "hora": _hora(_texto(show, ".gig__hora")),
                "formato": "curso" if "escola" in categorias else "show",
                "gratis": False,
                **foto_do_bloco(show, ".gig__foto img", "https://clubedejazzdocafe.com"),
                "link": link.attributes["href"],
            }
        )
    return eventos


def ler_cafe_com_letras(html: HTMLParser) -> list[dict]:
    eventos = []
    for linha in html.css("a[data-event-start]"):
        titulo = _texto(linha, ".ev-t")
        if not titulo:
            continue
        inicio = linha.attributes["data-event-start"]
        livro = linha.attributes.get("data-event-category") == "books"
        eventos.append(
            {
                "titulo": titulo,
                "descricao": _texto(linha, ".ev-complemento"),
                "inicio": inicio[:10],
                "hora": inicio[11:16] or None,
                "formato": "leitura" if livro else "show",
                "gratis": "gratuita" in (_texto(linha, ".couvert") or "").lower(),
                "link": linha.attributes["href"],
            }
        )
    return eventos


def ler_teatro_feluma(html: HTMLParser) -> list[dict]:
    eventos = []
    for bloco in html.css(".mec-event-article"):
        link, dia = bloco.css_first(".mec-event-title a"), _texto(bloco, ".mec-event-date")
        data = _DIA_POR_EXTENSO.match((dia or "").lower())
        if link is None or not data or data[2] not in _MESES:
            continue
        titulo = texto_limpo(link.text())
        eventos.append(
            {
                "titulo": titulo,
                "descricao": None,
                "inicio": f"{data[3]}-{_MESES.index(data[2]) + 1:02}-{int(data[1]):02}",
                "hora": _hora(_texto(bloco, ".mec-start-time")),
                # A casa não diz o tipo; o título costuma começar por ele.
                "formato": titulo.split()[0].lower().replace("á", "a"),
                "gratis": False,
                **foto_do_bloco(bloco, ".mec-event-img img", "https://teatrofeluma.org.br"),
                "link": link.attributes["href"],
            }
        )
    return eventos


def _texto(bloco: Node, seletor: str) -> str | None:
    achado = bloco.css_first(seletor)
    return texto_limpo(achado.text()) if achado else None


def _hora(texto: str | None) -> str | None:
    """A hora de começar: de "13h30 às 17h30" sai "13:30"."""
    achado = re.match(r"(\d{1,2})(?:h|:)(\d{2})?", texto or "")
    return f"{int(achado[1]):02}:{achado[2] or '00'}" if achado else None


CASAS = {
    "clube_de_jazz": {
        "pagina": "https://clubedejazzdocafe.com/agenda/",
        "local": "Clube de Jazz do Café com Letras",
        "ler": ler_clube_de_jazz,
    },
    "cafe_com_letras": {
        "pagina": "https://www.cafecomletras.com.br/programacao",
        "local": "Café com Letras",
        "ler": ler_cafe_com_letras,
        "foto": "figure.foto img[src^='/img/destaques/']",
    },
    "teatro_feluma": {
        "pagina": "https://teatrofeluma.org.br/",
        "local": "Teatro Feluma",
        "ler": ler_teatro_feluma,
        # Em recesso, o calendário do site (Modern Events Calendar) mostra só este aviso.
        "vazia": "Nenhum evento encontrado",
    },
}
