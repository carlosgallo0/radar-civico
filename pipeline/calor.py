"""A base do calendário do calor: a máxima de cada dia na Pampulha e no Cercadinho (INMET).

O robô traz sozinho o ano corrente e o anterior (connectors/inmet_historico.py). Este arquivo
guarda os anos já fechados, para o calendário não esperar a coleta: o site junta os dois, e o dado
do robô vale mais. Roda à mão, com os anos que faltarem.

Uso: uv run python -m pipeline.calor 2024 2025 2026
"""

import json
import sys
from pathlib import Path

from connectors.http import ClienteEducado
from connectors.inmet_historico import ENDERECO, PAGINA, TAMANHO_MAXIMO, dias_por_estacao

SAIDA = Path(__file__).resolve().parents[1] / "site/src/lib/calor.json"


def gravar(anos: dict[str, dict[str, dict[str, float]]], saida: Path = SAIDA) -> None:
    """Junta os anos lidos aos que já estavam guardados."""
    antes = json.loads(saida.read_text("utf-8"))["dias"] if saida.exists() else {}
    dias = dict(sorted({**antes, **anos}.items()))
    texto = json.dumps({"url": PAGINA, "dias": dias}, separators=(",", ":"))
    saida.write_text(texto + "\n", "utf-8", newline="\n")


def main() -> None:
    cliente = ClienteEducado()
    lidos = {}
    for ano in sys.argv[1:]:
        conteudo = cliente.obter(ENDERECO.format(ano=ano), maximo=TAMANHO_MAXIMO)
        lidos[ano] = dias_por_estacao(conteudo)
        print(ano, {nome: len(dias) for nome, dias in lidos[ano].items()})
    gravar(lidos)


if __name__ == "__main__":
    main()
