"""Agenda cultural oficial de BH (Portal Belo Horizonte, da Prefeitura).

Reúne shows, teatro, exposições, cinema, feiras e oficinas de centenas de casas, públicas e
privadas. A busca do portal devolve 10 eventos por página; pedimos os que acontecem dentro de
JANELA e, numa segunda passada, só os gratuitos, porque a lista não diz o preço.
"""

import re
from collections.abc import Iterator
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlencode, urljoin

import httpx
from selectolax.lexbor import LexborHTMLParser as HTMLParser
from selectolax.lexbor import LexborNode as Node

from connectors.base import Item, RawItem
from connectors.datas import dias_da_semana
from connectors.feeds import LIMITE_LINHA_FINA, texto_limpo
from connectors.http import ClienteEducado, ColetaNaoPermitida
from connectors.imagens import foto_do_bloco

PORTAL = "https://portalbelohorizonte.com.br"
BRASILIA = timezone(timedelta(hours=-3))
JANELA = timedelta(days=90)
SEMANA = timedelta(days=7)
MAXIMO_DE_PAGINAS = 40
# Temporadas cuja página é aberta para saber em que dias da semana acontecem.
MAXIMO_DE_TEMPORADAS = 25
GRATUITO = {"field_entrada_social_value[Gratuito]": "Gratuito"}

_DIA = r"(Hoje|Amanhã|\d{2}/\d{2}/\d{4})"
_PERIODO = re.compile(rf"^{_DIA}(?: até {_DIA})?$")


class AgendaMudou(Exception):
    """A página respondeu, mas não tem eventos legíveis: provavelmente mudou de formato."""


class ConectorAgendaBH:
    # Cada evento tem página própria: dá para conferir se ela ainda existe.
    reverifica = True

    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: o portal não diz quando o evento foi cadastrado.
        hoje = datetime.now(BRASILIA).date()
        eventos = self._buscar(hoje)
        if not eventos:
            raise AgendaMudou("Nenhum evento na agenda")
        gratuitos = self._buscar(hoje, GRATUITO).keys()
        self._ler_temporadas(eventos)
        return [
            RawItem(source_id=self.name, url=url, payload={**e, "gratis": url in gratuitos})
            for url, e in eventos.items()
        ]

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

    def _ler_temporadas(self, eventos: dict[str, dict]) -> None:
        """Uma peça fica semanas em cartaz sem ter sessão todo dia: só a página dela diz quando."""
        temporadas = [url for url, e in eventos.items() if _e_temporada(e)]
        for url in temporadas[:MAXIMO_DE_TEMPORADAS]:
            try:
                pagina = self._cliente.obter(url).decode("utf-8", "replace")
            except (httpx.HTTPError, ColetaNaoPermitida):
                continue  # sem os dias, o site manda conferir
            if dias := ler_dias(HTMLParser(pagina)):
                eventos[url]["dias"] = dias

    def _buscar(self, hoje: date, filtro: dict[str, str] | None = None) -> dict[str, dict]:
        consulta = {
            "field_classificacao_do_evento_value": "cultural",
            # No portal os nomes são ao contrário: "value" é o limite do começo do evento.
            "field_data_value": (hoje + JANELA).isoformat(),
            "field_data_end_value": hoje.isoformat(),
            **(filtro or {}),
        }
        eventos: dict[str, dict] = {}
        for pagina in range(MAXIMO_DE_PAGINAS):
            url = f"{PORTAL}/eventos?{urlencode({**consulta, 'page': pagina})}"
            html = HTMLParser(self._cliente.obter(url).decode("utf-8", "replace"))
            eventos |= dict(ler_pagina(html, hoje))
            if pagina >= ultima_pagina(html):
                break
        return eventos


def _e_temporada(evento: dict) -> bool:
    if evento["formato"] in ("exposicao", "salao") or "programação" in evento["titulo"].lower():
        return False
    if evento["inicio"] is None:
        return True
    return date.fromisoformat(evento["fim"]) - date.fromisoformat(evento["inicio"]) >= SEMANA


def ler_dias(html: HTMLParser) -> list[int]:
    """Os dias da semana, do campo em que o portal explica os horários."""
    campo = html.css_first(".business-hours .field--name-field-data-adicional")
    return dias_da_semana(campo.text()) if campo else []


def ultima_pagina(html: HTMLParser) -> int:
    """A maior página citada nos links de paginação, contando do zero."""
    links = (a.attributes.get("href") or "" for a in html.css("a[href*='page=']"))
    return max((int(n) for link in links for n in re.findall(r"[?&]page=(\d+)", link)), default=0)


def ler_pagina(html: HTMLParser, hoje: date) -> Iterator[tuple[str, dict]]:
    blocos = html.css(".listing-block")
    ilegiveis = 0
    for bloco in blocos:
        evento = _ler_evento(bloco, hoje)
        if evento is None:
            ilegiveis += 1
        else:
            yield evento
    if ilegiveis > len(blocos) / 2:
        raise AgendaMudou(f"{ilegiveis} de {len(blocos)} eventos ilegíveis")


def _ler_evento(bloco: Node, hoje: date) -> tuple[str, dict] | None:
    titulo = bloco.css_first(".title a")
    marcador = bloco.css_first("[data-local]")
    periodo = _texto(bloco, ".date-event")
    if titulo is None or not periodo or not (achado := _PERIODO.match(periodo)):
        return None

    inicio, fim = (_dia(d, hoje) for d in achado.groups())
    # "Hoje até 28/02" é o portal dizendo que já começou, sem dizer quando.
    ja_comecou = fim is not None and achado[1] == "Hoje"
    caminho = titulo.attributes.get("href") or ""
    formato, tipo = _classificacao(caminho)
    return urljoin(PORTAL, caminho), {
        "titulo": texto_limpo(titulo.text()),
        "descricao": texto_limpo(_texto(bloco, ".description"), LIMITE_LINHA_FINA),
        "inicio": None if ja_comecou else inicio.isoformat(),
        "fim": (fim or inicio).isoformat(),
        "hora": _hora(_texto(bloco, ".hour-event")),
        "local": (marcador.attributes.get("data-local") or "").strip() if marcador else "",
        "formato": formato,
        "tipo": tipo,
        **foto_do_bloco(bloco, ".item-image img", PORTAL),
    }


def _texto(bloco: Node, seletor: str) -> str | None:
    achado = bloco.css_first(seletor)
    return texto_limpo(achado.text()) if achado else None


def _dia(texto: str | None, hoje: date) -> date | None:
    if not texto:
        return None
    if texto in ("Hoje", "Amanhã"):
        return hoje + timedelta(days=texto == "Amanhã")
    return datetime.strptime(texto, "%d/%m/%Y").date()


def _hora(texto: str | None) -> str | None:
    """A hora de começar. "00:00 às 23:59" é o portal dizendo que não sabe."""
    if not texto or texto.startswith("00:00"):
        return None
    achado = re.match(r"\d{2}:\d{2}", texto)
    return achado[0] if achado else None


def _classificacao(caminho: str) -> tuple[str, str]:
    """De ".../eventos/show/musica/nome-do-show" saem o formato "show" e o tipo "musica"."""
    achado = re.search(r"/eventos/([^/]+)/([^/]+)/[^/]+$", caminho)
    return (achado[1], achado[2]) if achado else ("", "")
