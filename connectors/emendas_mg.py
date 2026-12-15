"""Emendas parlamentares estaduais do ano: quem indicou, para onde, para quê e quanto já foi pago.

Pelo portal de dados abertos de Minas (CKAN). O robots.txt fecha `/api/` e pede 10 s entre
acessos; o portal é de órgão público e vale a LAI (ver a ADR 0015): a espera é respeitada.
A busca filtrada do portal (datastore) está vazia, então o arquivo das indicações vem
inteiro (uns 40 MB, todos os anos) e só o ano corrente fica.
"""

import csv
import io
import json
from datetime import date, datetime
from typing import Any

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado
from connectors.leis import BRASILIA

PORTAL = "https://dados.mg.gov.br"
CONJUNTO = "portal_emendas_estaduais"
RECURSO = "Emendas Estaduais - Indicações"
TAMANHO_MAXIMO = 120 * 1024 * 1024
COLUNAS = {
    "ano_exercicio", "responsavel_id", "responsavel", "municipio", "beneficiario_nome",
    "beneficiario_tipo", "funcao_descricao", "valor_indicacao", "valor_pago", "status_indicacao",
}  # fmt: skip


class PortalMudou(Exception):
    """O portal respondeu, mas não com o que sempre respondeu."""


def hoje_em_bh() -> date:
    return datetime.now(BRASILIA).date()


class ConectorEmendasMG:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: o pagamento de uma emenda muda meses depois de ela sair.
        hoje = hoje_em_bh()
        linhas = self._indicacoes()
        for ano in (hoje.year, hoje.year - 1):  # no começo do ano, as novas ainda não saíram
            do_ano = [enxugar(linha) for linha in linhas if linha["ano_exercicio"] == str(ano)]
            if do_ano:
                payload = {"ano": ano, "lido_em": hoje.isoformat(), "emendas": do_ano}
                return [RawItem(source_id=self.name, url=endereco(ano), payload=payload)]
        raise PortalMudou("Nenhuma emenda estadual neste ano nem no anterior")

    def parse(self, raw: RawItem) -> list[Item]:
        return [
            Item(
                source_id=raw.source_id,
                tipo="indicador",
                titulo=f"Emendas estaduais de {raw.payload['ano']}",
                url=raw.url,
            )
        ]

    def _indicacoes(self) -> list[dict[str, str]]:
        resposta = json.loads(
            self._cliente.obter(f"{PORTAL}/api/3/action/package_show?id={CONJUNTO}")
        )
        if not resposta.get("success"):
            raise PortalMudou(f"O portal não achou o conjunto {CONJUNTO}")
        recursos = [r for r in resposta["result"]["resources"] if r["name"].strip() == RECURSO]
        if not recursos:
            raise PortalMudou(f"O conjunto {CONJUNTO} não tem mais o arquivo {RECURSO!r}")
        texto = self._cliente.obter(recursos[0]["url"], maximo=TAMANHO_MAXIMO).decode("utf-8-sig")
        leitor = csv.DictReader(io.StringIO(texto), delimiter=";")
        if faltam := COLUNAS - set(leitor.fieldnames or []):
            raise PortalMudou(f"Faltam colunas no arquivo das indicações: {sorted(faltam)}")
        return list(leitor)


def endereco(ano: int) -> str:
    return f"{PORTAL}/dataset/{CONJUNTO}?ano={ano}"


def enxugar(linha: dict[str, str]) -> dict[str, Any]:
    """Só o que o site usa. O arquivo também traz banco, agência e conta: nada disso fica."""
    return {
        "codigo": linha["responsavel_id"].strip(),
        "parlamentar": " ".join(linha["responsavel"].split()),
        "cidade": " ".join(linha["municipio"].split()),
        "beneficiario": " ".join(linha["beneficiario_nome"].split()),
        "tipo": " ".join(linha["beneficiario_tipo"].split()),
        "area": " ".join(linha["funcao_descricao"].split()),
        "valor": numero(linha["valor_indicacao"]),
        "pago": numero(linha["valor_pago"]),
        "impedida": linha["status_indicacao"].strip().upper().startswith("REPROVAD"),
    }


def numero(texto: str) -> float:
    """ "180000,0" → 180000.0; vazio → 0."""
    texto = (texto or "").strip()
    return float(texto.replace(".", "").replace(",", ".")) if texto else 0.0
