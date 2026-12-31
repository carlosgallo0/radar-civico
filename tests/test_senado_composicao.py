import json
from datetime import UTC, datetime

import pytest

from connectors.leis import RespostaInesperada
from connectors.senado_composicao import (
    API,
    COLEGIADOS,
    SENADORES,
    ConectorSenadoComposicao,
    desde,
    nome_do_bloco,
)

DESDE = datetime(2026, 12, 30, tzinfo=UTC)
CPI_VAZIA = {"ComissoesCongressoNacional": {"Colegiados": {"Colegiado": {"CodigoColegiado": "1"}}}}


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
        if url == SENADORES:
            return self._fixture("senado_composicao/senadores.json")
        if url == COLEGIADOS:
            return self._fixture("senado_composicao/colegiados.json")
        if url == f"{API}/comissao/38":
            return self._fixture("senado_composicao/comissao_38.json")
        return json.dumps(CPI_VAZIA).encode()


@pytest.fixture
def cliente(fixture):
    return ClienteFalso(fixture)


@pytest.fixture
def payload(cliente):
    [raw] = ConectorSenadoComposicao("senado_composicao", cliente).fetch(DESDE)
    return raw.payload


def test_os_81_com_bloco_genero_e_condicao(payload):
    senadores = payload["parlamentares"]
    assert payload["casa"] == "senado"
    assert len(senadores) == 81
    assert sum(s["genero"] == "feminino" for s in senadores) == 15
    assert sum(s["condicao"] == "suplente" for s in senadores) == 10
    alan = next(s for s in senadores if s["nome"] == "Alan Rick")
    assert alan["bloco"] == "Aliança"
    assert alan["uf"] == "AC"
    assert alan["desde"] == "2023-02-01"
    assert alan["foto"].endswith("/senador5672.jpg")


def test_desde_e_o_exercicio_que_esta_valendo():
    mandato = {
        "Exercicios": {
            "Exercicio": [
                {"DataInicio": "2026-10-06"},
                {"DataInicio": "2024-02-21", "DataFim": "2026-07-30"},
            ]
        }
    }
    assert desde(mandato) == "2026-10-06"
    # Um só exercício vem como objeto, não como lista.
    assert desde({"Exercicios": {"Exercicio": {"DataInicio": "2020-11-03"}}}) == "2020-11-03"
    assert desde({}) is None


def test_nome_do_bloco():
    assert (
        nome_do_bloco("Bloco Parlamentar da Resistência Democrática") == "Resistência Democrática"
    )
    assert nome_do_bloco("Bloco Parlamentar Vanguarda") == "Vanguarda"
    assert nome_do_bloco(None) is None


def test_so_comissoes_do_senado_e_a_cpi_vazia_sai(payload, cliente):
    # A CMO é do Congresso (mista): nem é pedida. A CPI ainda não instalada vem sem ninguém.
    [cae] = payload["comissoes"]
    assert not any("CMO" in p for p in cliente.pedidos)
    assert (cae["sigla"], cae["tipo"]) == ("CAE", "permanente")
    assert cae["url"] == "https://legis.senado.leg.br/comissoes/comissao?codcol=38"
    assert len(cae["membros"]) == 52
    presidente = next(m for m in cae["membros"] if m["cargo"] == "Presidente")
    assert presidente["nome"] == "Renan Calheiros"  # sem o "Senador"
    assert presidente["partido"] == "MDB"
    assert not any(m["nome"] == "VAGO" for m in cae["membros"])


def test_lista_pela_metade_e_erro(fixture):
    corpo = json.loads(fixture("senado_composicao/senadores.json"))
    lista = corpo["ListaParlamentarEmExercicio"]["Parlamentares"]
    lista["Parlamentar"] = lista["Parlamentar"][:40]
    cliente = ClienteFalso(fixture, trocar={SENADORES: corpo})
    with pytest.raises(RespostaInesperada):
        ConectorSenadoComposicao("senado_composicao", cliente).fetch(DESDE)
