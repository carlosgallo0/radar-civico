"""Teste real, sem banco: cada fonte ativa ainda responde e ainda é legível?"""

import sys
from datetime import UTC, datetime, timedelta

from connectors.http import ClienteEducado
from pipeline import fontes


def main() -> int:
    cliente = ClienteEducado()
    falhas = 0
    for fonte in fontes.ativas(fontes.carregar()):
        try:
            conector = fontes.criar_conector(fonte, cliente)
            raws = conector.fetch(datetime.now(UTC) - timedelta(days=14))
            itens = [item for raw in raws for item in conector.parse(raw)]
            if not itens:
                raise ValueError("nenhum item nos últimos 14 dias")
            print(f"ok    {fonte.id}: {len(itens)} itens, ex.: {itens[0].titulo[:70]}")
        except Exception as erro:
            falhas += 1
            print(f"ERRO  {fonte.id}: {type(erro).__name__}: {erro}")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
