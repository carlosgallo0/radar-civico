from datetime import UTC, datetime, timedelta

from connectors.base import Item, RawItem
from pipeline import banco, exportar, fontes

AGORA = datetime.now(UTC)


def lei(**mudancas):
    return {
        "sigla": "PL", "numero": "10", "ano": "2026", "ementa": "Cria um programa.",
        "resumo": None, "autores": [], "situacao": "Em análise", "temas": [],
        "data": "2026-12-04", **mudancas,
    }  # fmt: skip


def test_especie():
    especies = {
        s: exportar.preparar_lei("u", lei(sigla=s))["especie"] for s in ("PL", "LEI", "DEC")
    }
    assert especies == {"PL": "projeto", "LEI": "lei", "DEC": "decreto"}


def test_ler_do_banco(conn):
    fontes.sincronizar(conn, fontes.carregar())

    def item(url, quando):
        return Item(
            source_id="o_fator", tipo="noticia", titulo="BH teste", url=url, publicado_em=quando
        )

    raws = [
        RawItem(source_id="almg", url="https://almg.example/1", payload=lei(situacao=situacao))
        for situacao in ("Em análise", "Arquivado")
    ]
    banco.gravar(
        conn,
        raws,
        [
            item("https://x.example/nova", AGORA - timedelta(hours=1)),
            item("https://x.example/velha", AGORA - timedelta(days=400)),
        ],
    )
    dados = exportar.ler(conn)
    assert [n["url"] for n in dados["noticias"]] == ["https://x.example/nova"]
    assert dados["noticias"][0]["eixo"] == "politica"
    assert [x["situacao"] for x in dados["leis"]] == ["Arquivado"]  # só a versão mais recente


def test_montar_sem_nada_no_banco():
    dados = exportar.montar([], [], [], [], {}, [], [], [], datetime(2026, 12, 10, 20, tzinfo=UTC))
    assert [dados[p] for p in ("noticias", "leis", "eventos", "filmes")] == [[], [], [], []]
