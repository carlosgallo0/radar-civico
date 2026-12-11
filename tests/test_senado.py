from datetime import UTC, datetime

import pytest

from connectors.leis import RespostaInesperada
from connectors.senado import ConectorSenado

DESDE = datetime(2026, 12, 8, tzinfo=UTC)


class ClienteFalso:
    def __init__(self, cheia, vazia):
        self.cheia, self.vazia, self.pedidos = cheia, vazia, []

    def obter(self, url):
        self.pedidos.append(url)
        return self.cheia if url.endswith("/t/PL/o/TIPO_ANO_NUMERO_DESC/p/1") else self.vazia


@pytest.fixture
def cliente(fixture):
    return ClienteFalso(fixture("senado_novas.html"), fixture("senado_vazio.html"))


def test_projeto(cliente):
    conector = ConectorSenado("senado", cliente)
    raw = conector.fetch(DESDE)[0]
    assert raw.url.endswith("/materia/176940")
    assert raw.payload["ementa"] == 'Altera a Lei nº 1, para ampliar o prazo "de teste".'
    assert raw.payload["autores"] == [
        {"nome": "Senadora Fulana de Teste", "partido": "PXX/MS", "parlamentar": True},
        {"nome": "Senador Beltrano", "partido": "PYY/RO", "parlamentar": True},
    ]
    [item] = conector.parse(raw)
    assert item.tipo == "proposicao"
    assert item.titulo.startswith("Projeto de lei 6.247/2026: Altera a Lei nº 1")
    assert item.publicado_em == datetime(2026, 12, 10, 15, tzinfo=UTC)


def test_complemento_no_nome_e_autor_que_nao_e_senador(cliente):
    raw = ConectorSenado("senado", cliente).fetch(DESDE)[1]
    assert (raw.payload["numero"], raw.payload["ano"]) == ("4614", "2019")
    assert raw.payload["autores"] == [
        {"nome": "Câmara dos Deputados", "partido": None, "parlamentar": False}
    ]


def test_le_todas_as_paginas_e_todos_os_tipos(cliente):
    ConectorSenado("senado", cliente).fetch(DESDE)
    pedidos = [
        u.split("/novas/")[1].replace("/o/TIPO_ANO_NUMERO_DESC", "") for u in cliente.pedidos
    ]
    assert pedidos == [
        "t/PL/p/1", "t/PL/p/2", "t/PLP/p/1", "t/PEC/p/1",
    ]  # fmt: skip


def test_semana_sem_projetos_nao_e_erro(fixture):
    vazia = fixture("senado_vazio.html")
    assert ConectorSenado("senado", ClienteFalso(vazia, vazia)).fetch(DESDE) == []


def test_pagina_irreconhecivel_e_erro():
    cliente = ClienteFalso(b"<html>Em manutencao</html>", b"")
    with pytest.raises(RespostaInesperada):
        ConectorSenado("senado", cliente).fetch(DESDE)
