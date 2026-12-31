"""Juros e dólar (Banco Central, séries SGS): o valor mais recente e o de um mês antes."""

import json
from datetime import UTC, date, datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlencode

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado

BRASILIA = timezone(timedelta(hours=-3))
API = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie}/dados"
UM_MES = timedelta(days=30)
JANELA = UM_MES + timedelta(days=15)  # sobra para feriados emendados

# indicador → (número da série, título, página para quem quer saber mais)
SERIES = {
    "selic": (432, "Taxa Selic", "https://www.bcb.gov.br/controleinflacao/taxaselic"),
    "dolar": (1, "Dólar", "https://www.bcb.gov.br/estabilidadefinanceira/historicocotacoes"),
}


class SerieMudou(Exception):
    """A resposta chegou, mas sem valor recente: a série mudou ou parou."""


class ConectorBcb:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: só interessa o valor de agora.
        hoje = datetime.now(UTC).astimezone(BRASILIA).date()
        itens = []
        for indicador, (serie, _, pagina) in SERIES.items():
            resposta = json.loads(self._cliente.obter(_endereco(serie, hoje)))
            dia, valor = ultimo(resposta, hoje)
            payload = {
                "indicador": indicador,
                "referencia": dia.isoformat(),
                "valores": {"br": valor},
            }
            if antes := ha_um_mes(resposta, dia):
                payload["antes"] = antes
            itens.append(RawItem(source_id=self.name, url=pagina, payload=payload))
        return itens

    def parse(self, raw: RawItem) -> list[Item]:
        _, titulo, _ = SERIES[raw.payload["indicador"]]
        return [Item(source_id=raw.source_id, tipo="indicador", titulo=titulo, url=raw.url)]


def _endereco(serie: int, hoje: date) -> str:
    consulta = {
        "formato": "json",
        "dataInicial": f"{hoje - JANELA:%d/%m/%Y}",
        "dataFinal": f"{hoje:%d/%m/%Y}",
    }
    return f"{API.format(serie=serie)}?{urlencode(consulta)}"


def ha_um_mes(resposta: list[dict[str, str]], dia: date) -> dict[str, Any] | None:
    """O último valor até 30 dias antes de `dia`, para dizer o que mudou."""
    try:
        antes, valor = ultimo(resposta, dia - UM_MES)
    except SerieMudou:
        return None
    return {"referencia": antes.isoformat(), "valores": {"br": valor}}


def ultimo(resposta: list[dict[str, str]], hoje: date) -> tuple[date, float]:
    """O mais recente até hoje: a Selic vem preenchida até a próxima reunião do Copom."""
    try:
        valores = [
            (datetime.strptime(r["data"], "%d/%m/%Y").date(), float(r["valor"])) for r in resposta
        ]
    except (KeyError, TypeError, ValueError) as erro:
        raise SerieMudou("Série ilegível") from erro
    passados = [v for v in valores if v[0] <= hoje]
    if not passados:
        raise SerieMudou("Nenhum valor recente")
    return max(passados)
