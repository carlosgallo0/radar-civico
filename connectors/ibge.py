"""Inflação, aluguel, desemprego e renda (IBGE, tabelas do SIDRA): o valor mais novo, por lugar.

Nos preços vem junto o mês anterior; no desemprego, o mesmo trimestre do ano anterior.
"""

import json
from datetime import datetime
from typing import Any

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado

API = "https://apisidra.ibge.gov.br/values"
PAGINA = "https://sidra.ibge.gov.br/tabela/{tabela}"

# (nível territorial, código) → lugar. O IPCA sai para a Grande BH; o desemprego e a renda, para a
# cidade.
LUGARES = {("1", "1"): "br", ("3", "31"): "mg", ("6", "3106200"): "bh", ("7", "3101"): "bh"}

# indicador → (tabela, título, o que pedir dela)
TABELAS = {
    "inflacao": (7060, "Inflação em 12 meses (IPCA)", "n1/all/n7/3101/v/2265/p/last 2/c315/7169"),
    "aluguel": (7060, "Aluguel em 12 meses (IPCA)", "n1/all/n7/3101/v/2265/p/last 2/c315/7448"),
    "desemprego": (4099, "Desemprego", "n1/all/n3/31/n6/3106200/v/4099/p/last 5"),
    # Renda média do trabalho principal, habitual (PNAD trimestral): de todos, dos homens e das
    # mulheres. A mesma tabela, três pedidos: cada lugar tem um valor por indicador.
    **{
        indicador: (5436, titulo, f"n1/all/n6/3106200/v/5932/p/last 1/c2/{sexo}")
        for indicador, titulo, sexo in (
            ("renda", "Renda do trabalho", 6794),
            ("renda_homens", "Renda do trabalho dos homens", 4),
            ("renda_mulheres", "Renda do trabalho das mulheres", 5),
        )
    },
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
                    url=pagina(indicador),
                    payload={"indicador": indicador, **lido},
                )
            )
        return itens

    def parse(self, raw: RawItem) -> list[Item]:
        _, titulo, _ = TABELAS[raw.payload["indicador"]]
        return [Item(source_id=raw.source_id, tipo="indicador", titulo=titulo, url=raw.url)]


def pagina(indicador: str) -> str:
    """Um endereço por indicador, porque o banco guarda a última versão de cada endereço.

    O primeiro indicador de cada tabela fica com o endereço dela; os outros ganham uma âncora.
    """
    tabela = TABELAS[indicador][0]
    primeiro = next(i for i, (t, _, _) in TABELAS.items() if t == tabela)
    endereco = PAGINA.format(tabela=tabela)
    return endereco if indicador == primeiro else f"{endereco}#{indicador}"


def ler_tabela(linhas: list[dict[str, str]]) -> dict[str, Any]:
    """Os valores do período mais novo e, se vieram outros, os do mais antigo, para comparar.

    O lugar ainda sem número (o SIDRA põe "...") fica de fora.
    """
    por_periodo: dict[str, dict[str, Any]] = {}
    try:
        for r in linhas:
            periodo = por_periodo.setdefault(r["D3C"], {"referencia": r["D3N"], "valores": {}})
            if r["V"] not in ("...", "..", "-", "X"):
                periodo["valores"][LUGARES[(r["NC"], r["D1C"])]] = float(r["V"])
    except (KeyError, TypeError, ValueError) as erro:
        raise TabelaMudou("Tabela ilegível") from erro
    if not por_periodo or not por_periodo[max(por_periodo)]["valores"]:
        raise TabelaMudou(f"{len(por_periodo)} períodos, nenhum valor no mais novo")
    lido = dict(por_periodo[max(por_periodo)])
    antes = por_periodo[min(por_periodo)]
    if len(por_periodo) > 1 and antes["valores"]:
        lido["antes"] = antes
    return lido
