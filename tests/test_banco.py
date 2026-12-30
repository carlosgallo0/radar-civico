"""Precisa de um Postgres local em TEST_DATABASE_URL (o CI tem um)."""

from datetime import UTC, datetime, timedelta

import httpx
import psycopg
import pytest

from connectors.base import Item, RawItem
from pipeline import banco, coletar, exportar, fontes, saude, status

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


class AgendaFalsa:
    name = "agenda_bh"
    reverifica = True

    def __init__(self, slugs):
        self.slugs = slugs

    def fetch(self, since):
        return [
            RawItem(
                source_id=self.name, url=f"https://a.example/{s}", payload={"fim": "2999-01-01"}
            )
            for s in self.slugs
        ]

    def parse(self, raw):
        return [Item(source_id=raw.source_id, tipo="evento", titulo="Show", url=raw.url)]


class SiteFalso:
    """Só a página "mudou" continua no ar."""

    def obter(self, url):
        if not url.endswith("mudou"):
            pedido = httpx.Request("GET", url)
            raise httpx.HTTPStatusError("", request=pedido, response=httpx.Response(404))


def coletar_agenda(conn, monkeypatch, slugs):
    monkeypatch.setattr(fontes, "criar_conector", lambda *_: AgendaFalsa(slugs))
    fonte = fontes.Fonte(id="agenda_bh", nome="Agenda", tipo="html", ativo=True)
    assert coletar.coletar_fonte(conn, fonte, SiteFalso())["erro"] is None
    with conn.cursor(row_factory=psycopg.rows.dict_row) as cur:
        linhas = exportar._versoes_atuais(cur, "agenda_bh")
    return {linha["url"].rsplit("/", 1)[1]: linha["sumiu"] for linha in linhas}


def test_evento_que_sai_da_agenda(civico, monkeypatch):
    tudo = {"fica": False, "mudou": False, "caiu": False}
    assert coletar_agenda(civico, monkeypatch, list(tudo)) == tudo
    assert coletar_agenda(civico, monkeypatch, ["fica"]) == {**tudo, "caiu": True}
    assert coletar_agenda(civico, monkeypatch, list(tudo)) == tudo


def test_conferencia_sem_tempo_continua_na_proxima(civico, monkeypatch):
    coletar_agenda(civico, monkeypatch, ["fica", "mudou", "caiu", "antigo"])
    coletar_agenda(civico, monkeypatch, ["fica", "mudou", "caiu"])  # "antigo" saiu do ar

    # Sem tempo para conferir ninguém, não há aviso novo, e o antigo não se perde.
    monkeypatch.setattr(coletar, "TEMPO_DA_CONFERENCIA", 0)
    assert coletar_agenda(civico, monkeypatch, ["fica", "novo"]) == {
        "fica": False, "novo": False, "mudou": False, "caiu": False, "antigo": True,
    }  # fmt: skip

    # Na próxima, quem ficou para trás vem antes de quem acabou de sumir.
    run_id = banco.iniciar_run(civico, "agenda_bh")
    fila = [
        (url.rsplit("/", 1)[1], avisado)
        for url, avisado in banco.eventos_sumidos(civico, "agenda_bh", run_id)
    ]
    assert set(fila[:2]) == {("mudou", False), ("caiu", False)}
    assert set(fila[2:4]) == {("fica", False), ("novo", False)}
    assert fila[4:] == [("antigo", True)]


def test_sumico_em_massa_nao_gera_alarme(civico, monkeypatch):
    muitos = [f"e{i}" for i in range(coletar.MAXIMO_DE_SUMIDOS + 2)]
    coletar_agenda(civico, monkeypatch, muitos)
    assert not any(coletar_agenda(civico, monkeypatch, muitos[:1]).values())


def test_fonte_mal_cadastrada_nao_atrapalha_as_outras(conn):
    ruim = fontes.Fonte(id="ruim", nome="Ruim", tipo="rss", instancia="marte", ativo=True)
    fontes.sincronizar(conn, [ruim, FONTE])
    assert conn.execute("select id from civico.source where ativo").fetchall() == [("o_fator",)]
