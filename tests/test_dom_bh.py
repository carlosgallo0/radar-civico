import json
from datetime import UTC, date, datetime

import pytest

from connectors import dom_bh
from connectors.dom_bh import (
    ConectorDomBH,
    RespostaInesperada,
    atos_que_interessam,
    resumir,
    tipo_de_veto,
)

API = "https://api-dom.pbh.gov.br/api/v1"


@pytest.fixture
def dom(fixture):
    return lambda nome: fixture(f"dom_bh/{nome}")


class ClienteFalso:
    """Responde pela URL; o que não está no mapa é edição vazia ou o decreto de exemplo."""

    def __init__(self, dom):
        self.dom, self.pedidos = dom, []

    def obter(self, url):
        self.pedidos.append(url)
        if url == f"{API}/edicoes/buscarpublicacaopordata?data=2026-12-15":
            return self.dom("edicoes.json")
        if "buscarpublicacaopordata" in url:
            return b'{"success": true, "data": []}'
        if url == f"{API}/edicoes/7829/sumario":
            return self.dom("sumario.json")
        if url.endswith("/publicado"):
            return self.dom("ato_decreto.json")
        raise AssertionError(f"URL inesperada: {url}")


def ato(dom, nome):
    return json.loads(dom(f"ato_{nome}.json"))["data"]


def test_so_atos_do_executivo_nas_categorias_do_radar(dom):
    sumario = json.loads(dom("sumario.json"))["data"]
    atos = list(atos_que_interessam(sumario))
    categorias = {a["categoria"]["nome_categoria"] for a in atos}
    assert categorias <= set(dom_bh.CATEGORIAS)
    assert {"DECRETO", "PORTARIA", "LICITAÇÃO", "PROPOSIÇÃO DE LEI"} <= categorias
    assert all(a["orgao"]["sigla_orgao"] != "CMBH" for a in atos)
    # Notificações e autos de infração trazem nomes de cidadãos: nunca entram.
    assert not any("NOTIFICA" in a["descricao"] or "AUTO DE" in a["descricao"] for a in atos)


def test_coleta_a_edicao_do_dia(dom, monkeypatch):
    monkeypatch.setattr(dom_bh, "hoje_em_bh", lambda: date(2026, 12, 15))
    cliente = ClienteFalso(dom)
    raws = ConectorDomBH("dom_bh", cliente).fetch(datetime(2026, 12, 14, 12, tzinfo=UTC))
    assert len(raws) > 20
    assert len(raws) <= dom_bh.MAXIMO_DE_ATOS
    # Só olha os dias desde a última coleta: 14 e 15.
    assert sum("buscarpublicacaopordata" in p for p in cliente.pedidos) == 2
    raw = raws[0]
    assert raw.url.startswith("https://dom-web.pbh.gov.br/visualizacao/ato/")
    assert raw.payload["data"] == "2026-12-15"
    assert raw.payload["edicao"] == 7643


def test_nao_volta_mais_que_alguns_dias(dom, monkeypatch):
    monkeypatch.setattr(dom_bh, "hoje_em_bh", lambda: date(2026, 12, 15))
    cliente = ClienteFalso(dom)
    ConectorDomBH("dom_bh", cliente).fetch(datetime(2026, 1, 1, tzinfo=UTC))
    assert sum("buscarpublicacaopordata" in p for p in cliente.pedidos) == 4


def test_item_do_decreto(dom, monkeypatch):
    monkeypatch.setattr(dom_bh, "hoje_em_bh", lambda: date(2026, 12, 15))
    conector = ConectorDomBH("dom_bh", ClienteFalso(dom))
    raw = conector.fetch(datetime(2026, 12, 15, tzinfo=UTC))[0]
    [item] = conector.parse(raw)
    assert item.tipo == "ato_oficial"
    assert item.titulo.startswith("Altera o Decreto nº 18.373, de 7 de julho de 2023")
    assert item.linha_fina.startswith("Decreto · DECRETO Nº 19.866, DE 14 DE DEZEMBRO DE 2026.")
    assert item.publicado_em.date() == date(2026, 12, 15)


def test_resumo_do_decreto_e_a_ementa(dom):
    resumo = resumir("Decreto", ato(dom, "decreto")["conteudo_html"])
    assert resumo == (
        "Altera o Decreto nº 18.373, de 7 de julho de 2023, que dispõe sobre a organização da "
        "Procuradoria-Geral do Município."
    )


def test_resumo_do_veto(dom):
    conteudo = ato(dom, "proposicao")["conteudo_html"]
    assert tipo_de_veto(conteudo) == "Veto total"
    assert resumir("Veto total", conteudo).startswith("Dá o nome de José Bertoldo da Silva à Rua")
    assert tipo_de_veto("<p>Veto parcialmente a Proposição</p>") == "Veto parcial"


@pytest.mark.parametrize(
    ("nome", "categoria", "comeco"),
    [
        ("licitacao", "Licitação", "a contratação de empresa especializada"),
        ("extrato", "Contrato", "modificação qualitativa dos termos"),
        ("chamamento", "Chamamento", "Concessão de auxílio financeiro aos Blocos de Rua"),
    ],
)
def test_resumo_de_compras_e_contratos_e_o_objeto(dom, nome, categoria, comeco):
    resumo = resumir(categoria, ato(dom, nome)["conteudo_html"])
    assert resumo.startswith(comeco)
    assert len(resumo) <= dom_bh.TAMANHO_DO_RESUMO + 1


def test_resposta_sem_dados_e_erro(dom, monkeypatch):
    monkeypatch.setattr(dom_bh, "hoje_em_bh", lambda: date(2026, 12, 15))

    class Quebrado:
        def obter(self, url):
            return b'{"success": false, "message": "Unauthorized"}'

    with pytest.raises(RespostaInesperada):
        ConectorDomBH("dom_bh", Quebrado()).fetch(datetime(2026, 12, 15, tzinfo=UTC))


@pytest.mark.parametrize(
    ("categoria", "html", "esperado"),
    [
        ("Contrato", "<p>EXTRATO</p><p>Objeto do Contrato: Locação de micro-ônibus.</p>",
         "Locação de micro-ônibus."),
        ("Licitação", "<p>PREGÃO</p><p>OBJETO: AQUISIÇÃO DE KIT LANCHE</p>",
         "Aquisição de kit lanche"),
        ("Decreto", "<p>DECRETO Nº 1</p><p>O PREFEITO DE BELO HORIZONTE, no exercício</p>"
         "<p>Art. 1º – Ficam abertos créditos suplementares.</p>",
         "Ficam abertos créditos suplementares."),
    ],
)  # fmt: skip
def test_casos_da_leitura_real(categoria, html, esperado):
    assert resumir(categoria, html) == esperado


def test_relatorio_de_viagem_nao_e_contrato():
    sumario = [
        {"tipo": "A", "id": 1, "descricao": "EXTRATO - RELATÓRIO DE VIAGEM OFICIAL",
         "categoria": {"nome_categoria": "EXTRATO"}, "orgao": {"sigla_orgao": "SMDE"}},
        {"tipo": "A", "id": 2, "descricao": "EXTRATO DE CONTRATO",
         "categoria": {"nome_categoria": "EXTRATO"}, "orgao": {"sigla_orgao": "SMDE"}},
    ]  # fmt: skip
    assert [a["id"] for a in atos_que_interessam(sumario)] == [2]
