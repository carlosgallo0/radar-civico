"""Precisa de um Postgres local em TEST_DATABASE_URL (o CI tem um)."""

from datetime import UTC, datetime, timedelta

import psycopg
import pytest

from connectors.base import Item, RawItem
from pipeline import banco, coletar, fontes, saude, status

FONTE = fontes.Fonte(id="o_fator", nome="O Fator", tipo="rss", ativo=True)


@pytest.fixture
def civico(conn):
    fontes.sincronizar(conn, fontes.carregar())
    return conn


def noticia(titulo="Título", url="https://jornal.example/a", linha_fina="Linha"):
    raw = RawItem(
        source_id="o_fator", url=url, payload={"titulo": titulo, "linha_fina": linha_fina}
    )
    item = Item(source_id="o_fator", tipo="noticia", titulo=titulo, url=url, linha_fina=linha_fina)
    return [raw], [item]


def contar(conn, tabela):
    return conn.execute(f"select count(*) from civico.{tabela}").fetchone()[0]


class ConectorFalso:
    name = "o_fator"

    def __init__(self, erro=None):
        self.erro = erro

    def fetch(self, since):
        if self.erro:
            raise self.erro
        return noticia()[0]

    def parse(self, raw):
        return noticia()[1]


def rodar(conn, monkeypatch, erro=None):
    monkeypatch.setattr(fontes, "criar_conector", lambda *_: ConectorFalso(erro))
    return coletar.coletar_fonte(conn, FONTE, None)


def test_sincronizar_e_repetivel_e_desativa_o_que_saiu(civico):
    total = contar(civico, "source")
    fontes.sincronizar(civico, fontes.carregar())
    assert contar(civico, "source") == total == len(fontes.carregar())
    fontes.sincronizar(civico, [FONTE])
    assert civico.execute("select id from civico.source where ativo").fetchall() == [("o_fator",)]


def test_gravar_nao_duplica(civico):
    assert banco.gravar(civico, *noticia()) == 1
    assert banco.gravar(civico, *noticia()) == 0
    assert contar(civico, "item") == contar(civico, "raw_item") == 1


def test_titulo_corrigido_atualiza_o_item_e_guarda_as_duas_versoes(civico):
    banco.gravar(civico, *noticia("Titulo erado"))
    assert banco.gravar(civico, *noticia("Título certo")) == 0
    assert civico.execute("select titulo from civico.item").fetchall() == [("Título certo",)]
    assert contar(civico, "raw_item") == 2


def test_gravar_e_tudo_ou_nada(civico):
    raws, itens = noticia()
    ruim = itens[0].model_copy(update={"source_id": "nao_existe", "url": "https://x.example"})
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        banco.gravar(civico, raws, [*itens, ruim])
    assert contar(civico, "item") == contar(civico, "raw_item") == 0


def test_run_de_sucesso(civico, monkeypatch):
    rodar(civico, monkeypatch)
    linha = civico.execute(
        "select status, itens_lidos, itens_novos, fim from civico.run"
    ).fetchone()
    assert linha[:3] == ("ok", 1, 1) and linha[3]


def test_desde_quando(civico, monkeypatch):
    assert datetime.now(UTC) - banco.desde_quando(civico, "o_fator") > timedelta(days=6)
    rodar(civico, monkeypatch)
    assert datetime.now(UTC) - banco.desde_quando(civico, "o_fator") < timedelta(days=3)


def test_avisa_so_na_segunda_falha_seguida(civico, monkeypatch):
    rodar(civico, monkeypatch, ValueError("quebrou"))
    assert saude.falhando(civico) == {}
    rodar(civico, monkeypatch, ValueError("quebrou de novo"))
    assert saude.falhando(civico) == {"o_fator": "ValueError: quebrou de novo"}
    rodar(civico, monkeypatch)
    assert saude.falhando(civico) == {}


def test_execucao_interrompida_vira_erro(civico):
    antiga = banco.iniciar_run(civico, "o_fator")
    civico.execute("update civico.run set inicio = now() - interval '1 hour'")
    banco.iniciar_run(civico, "o_fator")
    situacao = civico.execute("select status from civico.run where id = %s", (antiga,)).fetchone()
    assert situacao == ("erro",)


def test_status(civico, monkeypatch):
    rodar(civico, monkeypatch)
    texto = status.gerar(civico, datetime(2026, 12, 10, 12, tzinfo=UTC))
    assert "| o_fator | 1 | 0 | 1 |" in texto
    assert "| estado_de_minas | 0 | 0 | 0 | nunca |" in texto
    assert "google_news" not in texto


def test_intervalo_entre_coletas(civico):
    assert not banco.coletada_ha_pouco(civico, "agenda_bh", 20)
    banco.finalizar_run(civico, banco.iniciar_run(civico, "agenda_bh"), erro="caiu")
    assert not banco.coletada_ha_pouco(civico, "agenda_bh", 20)
    banco.finalizar_run(civico, banco.iniciar_run(civico, "agenda_bh"))
    assert banco.coletada_ha_pouco(civico, "agenda_bh", 20)
    assert not banco.coletada_ha_pouco(civico, "agenda_bh", None)
