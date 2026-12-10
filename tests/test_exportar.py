from datetime import UTC, datetime, timedelta

import pytest

from connectors.base import Item, RawItem
from pipeline import banco, exportar, fontes

AGORA = datetime.now(UTC)


def noticia(titulo, url="https://jornal.example/x", instancias=("bh", "mg"), linha_fina=None):
    return {
        "titulo": titulo, "url": url, "instancias": list(instancias), "linha_fina": linha_fina,
    }  # fmt: skip


@pytest.mark.parametrize(
    ("dados", "esperado"),
    [
        (noticia("Câmara de BH aprova projeto"), "bh"),
        (noticia("Chuva forte", url="https://jornal.example/chuva-em-bh"), "bh"),
        (noticia("Chuva forte", linha_fina="Temporal atinge Belo Horizonte"), "bh"),
        (noticia("Sessão aprova projeto", instancias=["bh"]), "bh"),
        (noticia("Deputado mineiro assume cargo"), "mg"),
        (noticia("Governo entrega obra", instancias=["mg"]), "mg"),
        (noticia("Dólar fecha em alta"), "br"),
        (noticia("Debate sobre o BHTE"), "br"),
    ],
)
def test_lugar(dados, esperado):
    assert exportar.lugar(dados) == esperado


def lei(**mudancas):
    return {
        "sigla": "PL", "numero": "10", "ano": "2026", "ementa": "Cria um programa.",
        "resumo": None, "autores": [], "situacao": "Em análise", "temas": [],
        "data": "2026-12-04", **mudancas,
    }  # fmt: skip


def test_lei_simbolica():
    utilidade = lei(ementa="Declara de utilidade pública a Associação Teste.")
    assert exportar.preparar_lei("https://x", utilidade)["simbolico"]
    assert not exportar.preparar_lei("https://x", lei())["simbolico"]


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
            item("https://x.example/velha", AGORA - timedelta(days=30)),
        ],
    )
    dados = exportar.ler(conn)
    assert [n["url"] for n in dados["noticias"]] == ["https://x.example/nova"]
    assert [x["situacao"] for x in dados["leis"]] == ["Arquivado"]  # só a versão mais recente


def test_montar_sem_nada_no_banco():
    dados = exportar.montar([], [], [], [], {}, [], [], [], datetime(2026, 12, 10, 20, tzinfo=UTC))
    assert [dados[p] for p in ("noticias", "leis", "eventos", "filmes")] == [[], [], [], []]
