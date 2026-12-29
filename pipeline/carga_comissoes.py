"""Carga, de uma vez, das pautas antigas das comissões permanentes da Câmara de BH.

A coleta normal lê até 5 reuniões por rodada, as da semana. Para saber o que cada vereador
assinou e relatou no ano, a carga percorre a busca de reuniões do portal (aberta, a mesma do
plenário), comissão por comissão, e grava o resultado de cada reunião como a coleta grava.

uv run python -m pipeline.carga_comissoes                 # desde 1º de janeiro
uv run python -m pipeline.carga_comissoes 2026-03-01      # desde outra data

Com os 10 s que o robots.txt pede, são umas 3 horas. Para no prazo (`--minutos`) e, rodada
de novo, pula as reuniões que já estão no banco. Não abre `run` da fonte: se abrisse, a coleta
normal acharia que a fonte foi lida há pouco e pularia a semana.
"""

import argparse
import re
import sys
import time
import traceback
from collections.abc import Callable, Iterator
from datetime import date, datetime

import psycopg
from selectolax.lexbor import LexborHTMLParser as HTMLParser

from connectors.cmbh_comissoes import (
    LISTA,
    PAGINA_DA_REUNIAO,
    PORTAL,
    REUNIOES,
    ConectorCmbhComissoes,
    ler_lista,
)
from connectors.cmbh_plenario import hoje_em_bh
from connectors.cmbh_vereadores import chave
from connectors.http import ClienteEducado
from connectors.leis import RespostaInesperada
from pipeline import banco

FONTE = "cmbh_comissoes"
BUSCA = f"{PORTAL}/atividade-legislativa/pesquisar-reunioes"
MINUTOS = 320  # o GitHub corta o trabalho em 6 horas
MAXIMO_DE_PAGINAS = 60  # 7 reuniões por página; a de Saúde tem umas 20 páginas por ano
# A de Legislação e Justiça vê quase todo projeto: vem primeiro, para o caso de faltar tempo.
PRIMEIRA = "legislacao e justica"
QUEDAS = 3  # conexões com o banco que podem cair antes de desistir

_FORMULARIO = {
    "metodo": "", "paginaRequerida": "1", "urlReuniao": "", "mobile": "0", "idReuniao": "",
    "buscaViaUrl": "", "data": "", "orgaoPromotor": "", "assunto": "[assunto]",
}  # fmt: skip
_VISITA = re.compile(r"^Visita", re.IGNORECASE)
_DATA = re.compile(r"\s*-\s*(\d{2}/\d{2}/\d{4}).*$")


def orgaos(html: str) -> dict[str, str]:
    """Nome da comissão (sem "Comissão de") → código do órgão promotor na busca."""
    codigos = {}
    for opcao in HTMLParser(html).css("select#orgaoPromotor option"):
        nome = " ".join(opcao.text().split())
        codigo = opcao.attributes.get("value")
        if codigo and (curto := re.sub(r"^Comissão d[eao]s? ", "", nome)) != nome:
            codigos[chave(curto)] = codigo
    if not codigos:
        raise RespostaInesperada("A busca de reuniões da Câmara de BH mudou")
    return codigos


def ler_busca(html: str) -> list[dict]:
    """As reuniões de uma página de resultados: id, título e dia."""
    pagina = HTMLParser(html)
    reunioes = []
    for titulo in pagina.css("span.detalhar_reunioes[data-caminho]"):
        texto = " ".join(titulo.text().split())
        data = _DATA.search(texto)
        if not data:
            continue
        reunioes.append(
            {
                "id": titulo.attributes["data-caminho"].rsplit("=", 1)[-1],
                "titulo": texto[: data.start()],
                "dia": datetime.strptime(data[1], "%d/%m/%Y").date().isoformat(),
                "finalidade": None,
                "cancelada": False,
            }
        )
    if not reunioes and "Resultados da pesquisa" not in html:
        raise RespostaInesperada("A busca de reuniões da Câmara de BH mudou")
    return reunioes


def reunioes_desde(
    consultar: Callable[[dict], str], codigo: str, inicio: date, hoje: date
) -> Iterator[dict]:
    """Da mais nova para a mais velha, as que já aconteceram, até passar de `inicio`."""
    vistas: set[str] = set()
    for pagina in range(1, MAXIMO_DE_PAGINAS + 1):
        achadas = ler_busca(
            consultar({**_FORMULARIO, "orgaoPromotor": codigo, "paginaRequerida": str(pagina)})
        )
        if not achadas or all(r["id"] in vistas for r in achadas):
            return  # passou da última página, ou o portal devolveu a mesma outra vez
        for reuniao in achadas:
            vistas.add(reuniao["id"])
            dia = date.fromisoformat(reuniao["dia"])
            if dia < inicio:
                return
            if dia <= hoje and not _VISITA.match(reuniao["titulo"]):
                yield reuniao
        if len(achadas) < 7:
            return


def ja_gravadas(conn: psycopg.Connection) -> set[str]:
    linhas = conn.execute(
        "select distinct url from civico.raw_item where source_id = %s and url like %s",
        (FONTE, PAGINA_DA_REUNIAO + "%"),
    ).fetchall()
    return {url for (url,) in linhas}


def carregar(conn: psycopg.Connection, cliente: ClienteEducado, inicio: date, minutos: int) -> dict:
    prazo = time.monotonic() + minutos * 60
    conector = ConectorCmbhComissoes(FONTE, cliente)
    hoje = hoje_em_bh()
    lista = ler_lista(cliente.obter(LISTA).decode("utf-8", "replace"))
    codigos = orgaos(cliente.obter(BUSCA).decode("utf-8", "replace"))
    vistas = ja_gravadas(conn)
    conta = {"gravadas": 0, "sem_documento": 0, "ja_tinha": 0, "erros": 0, "acabou": True}

    def consultar(campos: dict) -> str:
        return cliente.consultar(f"{REUNIOES}/pesquisar.php", campos).decode("utf-8", "replace")

    comissoes = sorted(lista["permanentes"], key=lambda c: chave(c["nome"]) != PRIMEIRA)
    for comissao in comissoes:
        codigo = codigos.get(chave(comissao["nome"]))
        if not codigo:
            print(f"Sem código na busca: {comissao['nome']}", file=sys.stderr)
            continue
        antes = conta["gravadas"]
        for reuniao in reunioes_desde(consultar, codigo, inicio, hoje):
            if PAGINA_DA_REUNIAO + reuniao["id"] in vistas:
                conta["ja_tinha"] += 1
                continue
            if time.monotonic() >= prazo:
                conta["acabou"] = False
                return conta
            try:
                raw = conector._reuniao(comissao, reuniao)
            except Exception:
                traceback.print_exc()
                conta["erros"] += 1
                continue
            if raw is None:  # cancelada, ou sem resultado nem pauta em .docx
                conta["sem_documento"] += 1
                continue
            banco.gravar(conn, [raw], conector.parse(raw))
            vistas.add(raw.url)  # reunião conjunta aparece na busca de cada comissão
            conta["gravadas"] += 1
        print(f"{comissao['nome']}: {conta['gravadas'] - antes} reuniões gravadas", flush=True)
    return conta


def main() -> None:
    argumentos = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    argumentos.add_argument("inicio", nargs="?", type=date.fromisoformat)
    argumentos.add_argument("--minutos", type=int, default=MINUTOS)
    pedido = argumentos.parse_args()
    inicio = pedido.inicio or date(hoje_em_bh().year, 1, 1)
    fim = time.monotonic() + pedido.minutos * 60
    cliente = ClienteEducado()
    for tentativa in range(QUEDAS):
        minutos = max(0, int((fim - time.monotonic()) / 60))
        try:
            with banco.conectar() as conn:
                conta = carregar(conn, cliente, inicio, minutos)
            break
        except psycopg.OperationalError:
            # Em horas de carga, a conexão pode cair; a próxima volta pula o que já foi gravado.
            traceback.print_exc()
            if tentativa == QUEDAS - 1:
                raise
    print(conta)
    if not conta["acabou"]:
        print("Acabou o tempo: rode de novo para continuar de onde parou.")


if __name__ == "__main__":
    main()
