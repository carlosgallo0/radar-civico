"""Coleta as fontes ativas e grava no banco.

uv run python -m pipeline.coletar              # todas
uv run python -m pipeline.coletar o_fator      # só uma
"""

import os
import sys
import traceback

import psycopg

from connectors.http import ClienteEducado
from pipeline import banco, fontes


def coletar_fonte(conn: psycopg.Connection, fonte: fontes.Fonte, cliente: ClienteEducado) -> dict:
    """Coleta uma fonte. Erro da fonte vira registro em `run`, nunca derruba as outras."""
    run_id = banco.iniciar_run(conn, fonte.id)
    resultado = {"fonte": fonte.id, "lidos": 0, "novos": 0, "erro": None}
    try:
        conector = fontes.criar_conector(fonte, cliente)
        raws = conector.fetch(banco.desde_quando(conn, fonte.id))
        itens = [item for raw in raws for item in conector.parse(raw)]
        resultado["lidos"] = len(itens)
        resultado["novos"] = banco.gravar(conn, raws, itens)
    except psycopg.OperationalError:
        raise  # sem banco não há o que continuar
    except Exception as erro:
        traceback.print_exc()
        resultado["erro"] = f"{type(erro).__name__}: {erro}"[:1000]
    banco.finalizar_run(
        conn, run_id, lidos=resultado["lidos"], novos=resultado["novos"], erro=resultado["erro"]
    )
    return resultado


def relatorio(resultados: list[dict]) -> str:
    linhas = ["| Fonte | Lidos | Novos | Situação |", "|---|---:|---:|---|"]
    for r in resultados:
        linhas.append(f"| {r['fonte']} | {r['lidos']} | {r['novos']} | {r['erro'] or 'ok'} |")
    return "\n".join(linhas) + "\n"


def main(pedidas: list[str]) -> int:
    catalogo = fontes.carregar()
    escolhidas = [f for f in fontes.ativas(catalogo) if not pedidas or f.id in pedidas]
    if not escolhidas:
        print("Nenhuma fonte ativa com esse nome.", file=sys.stderr)
        return 2

    cliente = ClienteEducado()
    with banco.conectar() as conn:
        fontes.sincronizar(conn, catalogo)
        # Pedir a fonte pelo nome ignora o intervalo dela.
        resultados = [
            coletar_fonte(conn, f, cliente)
            for f in escolhidas
            if pedidas or not banco.coletada_ha_pouco(conn, f.id, f.intervalo_horas)
        ]

    texto = relatorio(resultados)
    print(texto)
    if resumo := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(resumo, "a", encoding="utf-8") as arquivo:
            arquivo.write(texto)
    # Uma fonte quebrada é assunto do aviso de saúde; só falha se nenhuma funcionou.
    return 1 if resultados and all(r["erro"] for r in resultados) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
