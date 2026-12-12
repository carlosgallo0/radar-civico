"""Agenda do prefeito de BH, pela API do Google Calendar.

A Prefeitura publica a agenda num Google Calendar público, ligado à página de agenda de
autoridades. O .ics de calendar.google.com é proibido pelo robots.txt; a API (googleapis.com)
não é, e lê agenda pública com uma chave gratuita, que fica em GOOGLE_API_KEY. A chave vai no
cabeçalho, nunca na URL: a URL aparece em erros e no banco.

Só título, local e horário. A descrição, onde às vezes vai quem participa, não é pedida.
"""

import json
import os
from datetime import UTC, date, datetime, time, timedelta, timezone
from typing import Any
from urllib.parse import quote, urlencode

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado

# Quando trocar o prefeito, troca o calendário: o novo está em PAGINA, no botão "Acesse a agenda".
CALENDARIO = (
    "c_3a94deaba00f52d89c1e995547ab673925bf616d84b21b2699f5b7f1696b553c@group.calendar.google.com"
)
PREFEITO = "Álvaro Damião"
PAGINA = "https://prefeitura.pbh.gov.br/agendadeautoridades"
API = "https://www.googleapis.com/calendar/v3/calendars"
BRASILIA = timezone(timedelta(hours=-3))
DIAS = 8
CAMPOS = "items(id,status,summary,location,start,end)"


class AgendaSemChave(Exception):
    """Falta a chave da API do Google em GOOGLE_API_KEY."""


class ConectorAgendaPrefeito:
    def __init__(self, name: str, cliente: ClienteEducado, chave: str | None = None):
        self.name = name
        self._cliente = cliente
        self._chave = chave or os.environ.get("GOOGLE_API_KEY")

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: interessa o que está marcado agora, e a agenda muda até a véspera.
        if not self._chave:
            raise AgendaSemChave("Defina GOOGLE_API_KEY para ler a agenda do prefeito.")
        hoje = datetime.now(UTC).astimezone(BRASILIA).date()
        resposta = json.loads(
            self._cliente.obter(endereco(hoje), cabecalhos={"X-Goog-Api-Key": self._chave})
        )
        payload = {
            "prefeito": PREFEITO,
            "lido_em": hoje.isoformat(),
            "compromissos": compromissos(resposta),
        }
        return [RawItem(source_id=self.name, url=PAGINA, payload=payload)]

    def parse(self, raw: RawItem) -> list[Item]:
        return [
            Item(
                source_id=raw.source_id,
                tipo="indicador",
                titulo=f"Agenda do prefeito {raw.payload['prefeito']}",
                url=raw.url,
            )
        ]


def endereco(hoje: date, dias: int = DIAS) -> str:
    """Do começo de hoje até o fim da janela, em horário de Brasília."""
    inicio = datetime.combine(hoje, time(), BRASILIA)
    consulta = {
        "timeMin": inicio.isoformat(),
        "timeMax": (inicio + timedelta(days=dias)).isoformat(),
        "singleEvents": "true",  # repetições viram um compromisso por dia
        "orderBy": "startTime",
        "maxResults": 250,
        "timeZone": "America/Sao_Paulo",
        "fields": CAMPOS,
    }
    return f"{API}/{quote(CALENDARIO)}/events?{urlencode(consulta)}"


def compromissos(resposta: dict[str, Any]) -> list[dict[str, Any]]:
    lista = []
    for e in resposta["items"]:
        if e.get("status") == "cancelled" or not (e.get("summary") or "").strip():
            continue
        dia_todo = "date" in e["start"]
        lista.append(
            {
                "titulo": " ".join(e["summary"].split()),
                "local": " ".join((e.get("location") or "").split()) or None,
                "dia_todo": dia_todo,
                "inicio": e["start"]["date" if dia_todo else "dateTime"],
                "fim": e["end"]["date" if dia_todo else "dateTime"],
            }
        )
    return lista
