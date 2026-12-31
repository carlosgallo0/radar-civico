import json
from datetime import UTC, datetime

import pytest

from connectors.almg_composicao import (
    API,
    COMISSOES,
    EM_EXERCICIO,
    ConectorAlmgComposicao,
    em_atividade,
    sexos,
)
from connectors.leis import RespostaInesperada

DESDE = datetime(2026, 12, 30, tzinfo=UTC)
FICHA_QUE_FALHA = 28859  # Adriano Alvarenga


class ClienteFalso:
    def __init__(self, fixture, trocar=None):
        self._fixture = fixture
        self._trocar = trocar or {}
        self.pedidos: list[str] = []

    def obter(self, url, cabecalhos=None):
        self.pedidos.append(url)
        assert cabecalhos == {"Accept": "application/json"}
        if url in self._trocar:
            return json.dumps(self._trocar[url]).encode()
        if url == EM_EXERCICIO:
            return self._fixture("almg_composicao/em_exercicio.json")
        if url == COMISSOES:
            return self._fixture("almg_composicao/comissoes.json")
        if url == f"{API}/comissoes/1?formato=json":
            return self._fixture("almg_composicao/comissao_1.json")
        if url == f"{API}/deputados/{FICHA_QUE_FALHA}?formato=json":
            raise ConnectionError("fora do ar")
        if url.startswith(f"{API}/deputados/"):
            ficha = json.loads(self._fixture("almg_composicao/deputado.json"))
            ficha["deputado"]["sexo"] = "F"
            return json.dumps(ficha).encode()
        raise AssertionError(f"pedido inesperado: {url}")


@pytest.fixture
def cliente(fixture):
    return ClienteFalso(fixture)


@pytest.fixture
def payload(cliente):
    [raw] = ConectorAlmgComposicao("almg_composicao", cliente).fetch(DESDE)
    return raw.payload


def test_os_77_com_foto_e_pagina(payload):
    deputados = payload["parlamentares"]
    assert payload["casa"] == "almg"
    assert len(deputados) == 77
    adalclever = next(d for d in deputados if d["nome"] == "Adalclever Lopes")
    assert adalclever["partido"] == "PV"
    assert adalclever["uf"] == "MG"
    assert adalclever["foto"] == (
        "https://www.almg.gov.br/export/sites/portal/a-assembleia/deputados/fotos/12193.jpg"
    )
    assert adalclever["url"].endswith("deputados-info.html?idDep=12193")


def test_genero_vem_das_comissoes_e_a_ficha_so_de_quem_falta(payload, cliente):
    deputados = {d["id"]: d for d in payload["parlamentares"]}
    # Na comissão: o histórico diz o sexo, e a ficha nem é pedida.
    assert deputados["12193"]["genero"] == "masculino"
    assert deputados["26098"]["genero"] == "feminino"  # Beatriz Cerqueira
    assert f"{API}/deputados/12193?formato=json" not in cliente.pedidos
    # Fora dela: a ficha, que também diz desde quando está no exercício.
    fichas = [p for p in cliente.pedidos if "/deputados/" in p and "em_exercicio" not in p]
    assert len(fichas) == 77 - len(
        sexos([json.loads(cliente._fixture("almg_composicao/comissao_1.json"))["comissao"]])
    )
    fora = next(
        d
        for d in payload["parlamentares"]
        if d["id"] not in {"12193", "26098", str(FICHA_QUE_FALHA)} and d["desde"]
    )
    assert fora["genero"] == "feminino"
    assert fora["desde"] == "2025-02-03"
    # A ficha que falhou não derruba a lista: o deputado fica sem gênero.
    assert deputados[str(FICHA_QUE_FALHA)]["genero"] is None


def test_so_comissoes_em_atividade_e_dos_tipos_do_radar(payload, fixture):
    todas = json.loads(fixture("almg_composicao/comissoes.json"))["list"]
    # Uma permanente em atividade, uma que acabou em 1990 e uma especial (de PEC ou veto).
    assert [c["id"] for c in em_atividade(todas)] == [1]
    [adm] = payload["comissoes"]
    assert (adm["nome"], adm["tipo"]) == ("Comissão de Administração Pública", "permanente")
    assert adm["url"].endswith("?idCom=1")
    assert len(adm["membros"]) == 14
    presidente = next(m for m in adm["membros"] if m["cargo"] == "Presidente")
    assert presidente == {
        "id": "12193",
        "nome": "Adalclever Lopes",
        "partido": "PV",
        "cargo": "Presidente",
        "suplente": False,
    }
    assert sum(m["suplente"] for m in adm["membros"]) == 7


def test_lista_pela_metade_e_erro(fixture):
    metade = json.loads(fixture("almg_composicao/em_exercicio.json"))
    metade["list"] = metade["list"][:50]
    cliente = ClienteFalso(fixture, trocar={EM_EXERCICIO: metade})
    with pytest.raises(RespostaInesperada):
        ConectorAlmgComposicao("almg_composicao", cliente).fetch(DESDE)
