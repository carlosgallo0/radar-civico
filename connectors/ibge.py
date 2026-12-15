"""Inflação e desemprego (IBGE, tabelas do SIDRA): o valor mais recente, por lugar."""

import json
from datetime import datetime
from typing import Any

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado

API = "https://apisidra.ibge.gov.br/values"
PAGINA = "https://sidra.ibge.gov.br/tabela/{tabela}"

# (nível territorial, código) → lugar. O IPCA sai para a Grande BH; o desemprego, para a cidade.
LUGARES = {("1", "1"): "br", ("3", "31"): "mg", ("6", "3106200"): "bh", ("7", "3101"): "bh"}

# indicador → (tabela, título, o que pedir dela)
TABELAS = {
    "inflacao": (7060, "Inflação em 12 meses (IPCA)", "n1/all/n7/3101/v/2265/p/last 1/c315/7169"),
    "desemprego": (4099, "Desemprego", "n1/all/n3/31/n6/3106200/v/4099/p/last 1"),
}


class TabelaMudou(Exception):
    """A resposta chegou, mas sem os valores esperados: a tabela mudou ou foi trocada."""


class ConectorIbge:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: só interessa o valor de agora.
        itens = []
        for indicador, (tabela, _, pedido) in TABELAS.items():
            endereco = f"{API}/t/{tabela}/{pedido}/h/n".replace(" ", "%20")
            lido = ler_tabela(json.loads(self._cliente.obter(endereco)))
            itens.append(
                RawItem(
                    source_id=self.name,
                    url=PAGINA.format(tabela=tabela),
                    payload={"indicador": indicador, **lido},
                )
            )
        return itens

    def parse(self, raw: RawItem) -> list[Item]:
        _, titulo, _ = TABELAS[raw.payload["indicador"]]
        return [Item(source_id=raw.source_id, tipo="indicador", titulo=titulo, url=raw.url)]


def ler_tabela(linhas: list[dict[str, str]]) -> dict[str, Any]:
    """Os valores do último período. O lugar ainda sem número (o SIDRA põe "...") fica de fora."""
    try:
        valores = {
            LUGARES[(r["NC"], r["D1C"])]: float(r["V"])
            for r in linhas
            if r["V"] not in ("...", "..", "-", "X")
        }
        periodos = {r["D3N"] for r in linhas}
    except (KeyError, TypeError, ValueError) as erro:
        raise TabelaMudou("Tabela ilegível") from erro
    if not valores or len(periodos) != 1:
        raise TabelaMudou(f"{len(valores)} valores, {len(periodos)} períodos")
    return {"referencia": periodos.pop(), "valores": valores}
