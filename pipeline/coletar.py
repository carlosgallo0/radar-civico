"""Coleta as fontes ativas e grava no banco.

uv run python -m pipeline.coletar              # todas
uv run python -m pipeline.coletar o_fator      # só uma
"""

import os
import signal
import sys
import time
import traceback
from collections.abc import Iterator
from contextlib import contextmanager

import httpx
import psycopg

from connectors.http import ClienteEducado
from pipeline import banco, composicao, fontes, regioes

# Se sumirem mais que isso de uma vez, é a fonte que está com problema, não os eventos.
MAXIMO_DE_SUMIDOS = 30
# A fonte mais lenta leva uns 5 minutos. Quem passa disso não pode segurar as outras.
LIMITE_POR_FONTE = 6 * 60  # segundos
# A conferência dos sumidos tem tempo próprio: o que não couber fica para a próxima coleta.
TEMPO_DA_CONFERENCIA = 90  # segundos
LIMITE_POR_PAGINA = 30  # segundos
# Banco fora do ar: depois de tantas fontes seguidas sem conexão, não adianta insistir.
QUEDAS_SEGUIDAS = 3


class TempoEsgotado(BaseException):
    """A fonte estourou o limite. Não é `Exception`, para nenhum conector a engolir sem querer."""


@contextmanager
def limite_de_tempo(segundos: int) -> Iterator[None]:
    """Interrompe o que estiver rodando. No Windows, que não tem SIGALRM, não faz nada."""
    if not hasattr(signal, "SIGALRM"):
        yield
        return

    def estourou(*_):
        raise TempoEsgotado(f"passou de {segundos} s")

    anterior = signal.signal(signal.SIGALRM, estourou)
    signal.alarm(segundos)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, anterior)


def coletar_fonte(conn: psycopg.Connection, fonte: fontes.Fonte, cliente: ClienteEducado) -> dict:
    """Coleta uma fonte. Erro da fonte vira registro em `run`, nunca derruba as outras."""
    run_id = banco.iniciar_run(conn, fonte.id)
    resultado = {"fonte": fonte.id, "lidos": 0, "novos": 0, "erro": None}
    try:
        with limite_de_tempo(LIMITE_POR_FONTE):
            conector = fontes.criar_conector(fonte, cliente)
            raws = conector.fetch(banco.desde_quando(conn, fonte.id))
            itens = [item for raw in raws for item in conector.parse(raw)]
            resultado["lidos"] = len(itens)
            resultado["novos"] = banco.gravar(conn, raws, itens)
        if getattr(conector, "reverifica", False):
            reverificar(conn, fonte.id, run_id, cliente)
    except psycopg.OperationalError:
        raise  # a conexão caiu: quem chamou abre outra para a próxima fonte
    except (Exception, TempoEsgotado) as erro:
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
    foram vistos, e o site avisa que podem ter sido cancelados. Quando o tempo acaba, os que
    faltam continuam como estavam, com aviso ou sem, e são os primeiros da próxima vez.
    """
    sumidos = banco.eventos_sumidos(conn, source_id, run_id)
    muitos = len(sumidos) > MAXIMO_DE_SUMIDOS
    comeco, adiados = time.monotonic(), 0
    for url, avisado in sumidos:
        if muitos:
            banco.confirmar_evento(conn, source_id, url)
        elif time.monotonic() - comeco >= TEMPO_DA_CONFERENCIA:
            adiados += 1
            if not avisado:
                banco.adiar_evento(conn, source_id, url, run_id)
        elif _pagina_existe(cliente, url):
            banco.confirmar_evento(conn, source_id, url)
        else:
            print(f"{source_id}: saiu do ar: {url}")
    if adiados:
        print(f"{source_id}: {adiados} de {len(sumidos)} sumidos ficaram para a próxima coleta")


def _pagina_existe(cliente: ClienteEducado, url: str) -> bool:
    try:
        with limite_de_tempo(LIMITE_POR_PAGINA):
            cliente.obter(url)
    except httpx.HTTPStatusError as erro:
        return erro.response.status_code not in (403, 404, 410)
    except (Exception, TempoEsgotado):
        traceback.print_exc()  # na dúvida, não assusta ninguém à toa
    return True


def coletar_todas(
    escolhidas: list[fontes.Fonte], cliente: ClienteEducado, *, forcar: bool = False
) -> list[dict]:
    """Uma conexão por fonte: se o banco cai no meio de uma, a próxima começa do zero."""
    resultados = []
    quedas = 0
    for fonte in escolhidas:
        try:
            with banco.conectar() as conn:
                if forcar or not banco.coletada_ha_pouco(conn, fonte.id, fonte.intervalo_horas):
                    resultados.append(coletar_fonte(conn, fonte, cliente))
            quedas = 0
        except Exception as erro:
            traceback.print_exc()
            texto = f"{type(erro).__name__}: {erro}"[:1000]
            resultados.append({"fonte": fonte.id, "lidos": 0, "novos": 0, "erro": texto})
            quedas = quedas + 1 if isinstance(erro, psycopg.OperationalError) else 0
            if quedas == QUEDAS_SEGUIDAS:
                print("Banco fora do ar: coleta interrompida.", file=sys.stderr)
                break
    return resultados


def apagar_vencidas(catalogo: list[fontes.Fonte]) -> None:
    """Mesmo desligada ou fora do ar, a fonte que não deixa arquivar perde o que venceu."""
    try:
        with banco.conectar() as conn:
            for fonte in catalogo:
                if fonte.prazo_dias:
                    banco.apagar_vencidas(conn, fonte.id, fonte.prazo_dias)
    except psycopg.Error:
        traceback.print_exc()  # a próxima coleta tenta de novo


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
    try:
        with banco.conectar() as conn:
            fontes.sincronizar(conn, catalogo)
    except psycopg.Error:
        traceback.print_exc()  # o cadastro é só um espelho: o da última vez serve
    # Pedir a fonte pelo nome ignora o intervalo dela.
    resultados = coletar_todas(escolhidas, cliente, forcar=bool(pedidas))

    apagar_vencidas(catalogo)
    try:
        with banco.conectar() as conn:
            composicao.sincronizar(conn)
    except psycopg.Error:
        traceback.print_exc()  # a composição é refeita na próxima coleta
    try:
        with banco.conectar() as conn:
            print(f"Regiões: {regioes.sincronizar(conn)} eventos mudaram")
    except Exception:
        traceback.print_exc()  # a região é refeita na próxima coleta

    texto = relatorio(resultados)
    print(texto)
    if resumo := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(resumo, "a", encoding="utf-8") as arquivo:
            arquivo.write(texto)
    # Uma fonte quebrada é assunto do aviso de saúde; só falha se nenhuma funcionou.
    return 1 if resultados and all(r["erro"] for r in resultados) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
