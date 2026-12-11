from datetime import UTC, datetime

import pytest

from connectors.cmbh import NORMAS, ConectorCmbh
from connectors.leis import RespostaInesperada

DESDE = datetime(2026, 12, 8, tzinfo=UTC)


class ClienteFalso:
    """Uma página de resultados por tipo; as seguintes vêm vazias."""

    def __init__(self, fixture, norma="cmbh_norma.html"):
        self.lista, self.norma, self.pedidos = fixture("cmbh_lista.html"), fixture(norma), []

    def consultar(self, url, campos):
        self.pedidos.append((url.rsplit("/", 1)[1], campos))
        if url.endswith("/proxy.php"):
            return self.norma
        return self.lista if campos["paginaRequerida"] == "1" else b"<div></div>"


def por_sigla(cliente):
    return {r.payload["sigla"]: r for r in reversed(ConectorCmbh("cmbh", cliente).fetch(DESDE))}


def test_lei(fixture):
    raw = por_sigla(ClienteFalso(fixture))["LEI"]
    assert raw.url.endswith("/pesquisar-legislacao/lei/12189/2026")
    assert raw.payload["data"] == "2026-11-25"  # a da publicação
    assert raw.payload["autores"] == [
        {"nome": "Fulana de Teste", "partido": None, "parlamentar": True},
        {"nome": "Beltrano", "partido": None, "parlamentar": True},
    ]
    [item] = ConectorCmbh("cmbh", None).parse(raw)
    assert (item.tipo, item.titulo) == (
        "lei", "Lei 12.189/2026: Institui a Política Municipal de Teste.",
    )  # fmt: skip


def test_palavras_chave_sem_os_nomes_proprios(fixture):
    raw = por_sigla(ClienteFalso(fixture))["LEI"]
    assert raw.payload["palavras_chave"] == "Criação, política, escola"


def test_decreto_e_da_prefeitura(fixture):
    raw = por_sigla(ClienteFalso(fixture, "cmbh_decreto.html"))["DEC"]
    assert raw.payload["data"] == "2026-12-10"
    assert raw.payload["autores"] == [{"nome": "Prefeitura", "partido": None, "parlamentar": False}]


def test_decreto_so_de_orcamento_fica_de_fora(fixture):
    cliente = ClienteFalso(fixture)
    raws = ConectorCmbh("cmbh", cliente).fetch(DESDE)
    assert sum(r.payload["sigla"] == "DEC" for r in raws) == 1
    assert sum(r.payload["sigla"] == "LEI" for r in raws) == 2


def test_pede_o_tipo_e_a_pagina_certos(fixture):
    cliente = ClienteFalso(fixture)
    ConectorCmbh("cmbh", cliente).fetch(DESDE)
    pedidas = [
        (c["tipoDeNorma"], c["paginaRequerida"]) for acao, c in cliente.pedidos
        if acao == "pesquisar.php"
    ]  # fmt: skip
    assert pedidas == [
        (tipo, str(p)) for tipo, paginas, _ in NORMAS.values() for p in range(1, paginas + 1)
    ]


def test_abre_poucas_para_caber_no_tempo(fixture, monkeypatch):
    monkeypatch.setitem(NORMAS, "LEI", ("codigo", 2, 1))
    cliente = ClienteFalso(fixture)
    raws = ConectorCmbh("cmbh", cliente).fetch(DESDE)
    assert sum(r.payload["sigla"] == "LEI" for r in raws) == 1


def test_busca_recusada_e_erro(fixture):
    cliente = ClienteFalso(fixture)
    cliente.lista = b"Pesquisa de fonte n\xc3\xa3o autorizada."
    with pytest.raises(RespostaInesperada):
        ConectorCmbh("cmbh", cliente).fetch(DESDE)
