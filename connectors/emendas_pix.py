"""Emendas Pix do ano: transferências especiais, pela API aberta do Transferegov.

A API também traz banco, agência e conta de quem recebe. Nada disso é pedido.
"""

import json
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlencode

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado

BASE = "https://api.transferegov.gestao.gov.br/transferenciasespeciais"
BRASILIA = timezone(timedelta(hours=-3))
POR_PAGINA = 1000
MAXIMO_DE_PAGINAS = 40

_PLANO = {
    "id_plano_acao": "id",
    "situacao_plano_acao": "situacao",
    "codigo_parlamentar_emenda_plano_acao": "codigo",
    "nome_parlamentar_emenda_plano_acao": "parlamentar",
    "cnpj_beneficiario_plano_acao": "cnpj",
    "nome_beneficiario_plano_acao": "beneficiario",
    "uf_beneficiario_plano_acao": "uf",
    "codigo_descricao_areas_politicas_publicas_plano_acao": "area",
    "valor_custeio_plano_acao": "custeio",
    "valor_investimento_plano_acao": "investimento",
}

Linhas = list[dict[str, Any]]


class TransferegovMudou(Exception):
    """A API respondeu, mas não com o que sempre respondeu."""


class ConectorEmendasPix:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: o pagamento de uma emenda muda meses depois de ela sair.
        hoje = datetime.now(UTC).astimezone(BRASILIA).date()
        ano, payload = self._ler(hoje)
        return [RawItem(source_id=self.name, url=endereco(ano), payload=payload)]

    def parse(self, raw: RawItem) -> list[Item]:
        return [
            Item(
                source_id=raw.source_id,
                tipo="indicador",
                titulo=f"Emendas Pix de {raw.payload['ano']}",
                url=raw.url,
            )
        ]

    def _ler(self, hoje: date) -> tuple[int, dict[str, Any]]:
        for ano in (hoje.year, hoje.year - 1):  # no começo do ano, as novas ainda não saíram
            planos = self._tudo("plano_acao_especial", list(_PLANO), ano_plano_acao=f"eq.{ano}")
            if planos:
                emendas = juntar(planos, self._pagamentos(ano))
                return ano, {"ano": ano, "lido_em": hoje.isoformat(), "emendas": emendas}
        raise TransferegovMudou("Nenhuma emenda Pix neste ano nem no anterior")

    def _pagamentos(self, ano: int) -> dict[int, float]:
        desde = f"gte.{ano}-01-01"
        return pagos(
            self._tudo(
                "empenho_especial", ["id_empenho", "id_plano_acao"], data_emissao_empenho=desde
            ),
            self._tudo(
                "documento_habil_especial",
                ["id_dh", "id_empenho", "valor_dh"],
                data_emissao_dh=desde,
            ),
            self._tudo(
                "ordem_pagamento_ordem_bancaria_especial",
                ["id_op_ob", "id_dh", "data_emissao_ob"],
                data_emissao_op=desde,
            ),
        )

    def _tudo(self, tabela: str, campos: list[str], **filtros: str) -> Linhas:
        linhas: Linhas = []
        for pagina in range(MAXIMO_DE_PAGINAS):
            consulta = {
                "select": ",".join(campos),
                **filtros,
                "order": campos[0],
                "limit": POR_PAGINA,
                "offset": pagina * POR_PAGINA,
            }
            lidas = json.loads(self._cliente.obter(f"{BASE}/{tabela}?{urlencode(consulta)}"))
            linhas += lidas
            if len(lidas) < POR_PAGINA:
                return linhas
        raise TransferegovMudou(f"{tabela}: mais páginas que o normal")


def endereco(ano: int) -> str:
    return f"{BASE}/plano_acao_especial?ano_plano_acao=eq.{ano}"


def pagos(empenhos: Linhas, documentos: Linhas, ordens: Linhas) -> dict[int, float]:
    """Quanto já caiu na conta, por emenda. O dinheiro anda por empenho, documento e ordem."""
    plano = {e["id_empenho"]: e["id_plano_acao"] for e in empenhos}
    com_ordem = {o["id_dh"] for o in ordens if o["data_emissao_ob"]}
    soma: dict[int, float] = defaultdict(float)
    for d in documentos:
        if d["id_dh"] in com_ordem and d["id_empenho"] in plano:
            soma[plano[d["id_empenho"]]] += d["valor_dh"] or 0
    return soma


def juntar(planos: Linhas, pago: dict[int, float]) -> Linhas:
    emendas = []
    for plano in planos:
        e = {curto: plano[campo] for campo, curto in _PLANO.items()}
        emendas.append(
            {
                "codigo": e["codigo"],
                "parlamentar": e["parlamentar"],
                "cnpj": e["cnpj"],
                "beneficiario": e["beneficiario"],
                "uf": e["uf"],
                "area": e["area"],
                "valor": (e["custeio"] or 0) + (e["investimento"] or 0),
                "pago": pago.get(e["id"], 0),
                "impedida": e["situacao"].startswith("IMPEDIDO"),
            }
        )
    return emendas
