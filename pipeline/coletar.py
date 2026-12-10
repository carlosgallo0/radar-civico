"""Coleta as fontes ativas e grava no banco.

uv run python -m pipeline.coletar              # todas
uv run python -m pipeline.coletar o_fator      # só uma
"""

import os
import sys
import traceback

import httpx
import psycopg

from connectors.http import ClienteEducado
from pipeline import banco, fontes

# Se sumirem mais que isso de uma vez, é a fonte que está com problema, não os eventos.
MAXIMO_DE_SUMIDOS = 30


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
        if getattr(conector, "reverifica", False):
            reverificar(conn, fonte.id, run_id, cliente)
    except psycopg.OperationalError:
        raise  # sem banco não há o que continuar
    except Exception as erro:
        traceback.print_exc()
        resultado["erro"] = f"{type(erro).__name__}: {erro}"[:1000]
    banco.finalizar_run(
        conn, run_id, lidos=resultado["lidos"], novos=resultado["novos"], erro=resultado["erro"]
    )
    return resultado


def reverificar(
    conn: psycopg.Connection, source_id: str, run_id: int, cliente: ClienteEducado
) -> None:
    """Confere, um a um, os eventos que saíram da lista da fonte.

    Os que ainda têm página são dados como vistos. Os outros ficam para trás na data em que
    foram vistos, e o site avisa que podem ter sido cancelados.
    """
    sumidos = banco.eventos_sumidos(conn, source_id, run_id)
    muitos = len(sumidos) > MAXIMO_DE_SUMIDOS
    for url in sumidos:
        if muitos or _pagina_existe(cliente, url):
            banco.confirmar_evento(conn, source_id, url)
        else:
            print(f"{source_id}: saiu do ar: {url}")


def _pagina_existe(cliente: ClienteEducado, url: str) -> bool:
    try:
        cliente.obter(url)
    except httpx.HTTPStatusError as erro:
        return erro.response.status_code not in (403, 404, 410)
    except Exception:
        traceback.print_exc()  # na dúvida, não assusta ninguém à toa
    return True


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
