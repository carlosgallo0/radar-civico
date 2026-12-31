import json
from datetime import UTC, datetime

import pytest

from connectors.camara_composicao import (
    DEPUTADAS,
    DEPUTADOS,
    PERMANENTES,
    ConectorCamaraComposicao,
)
from connectors.leis import RespostaInesperada

DESDE = datetime(2026, 12, 30, tzinfo=UTC)
MEMBROS = "https://dadosabertos.camara.leg.br/api/v2/orgaos/{}/membros?itens=100"


class ClienteFalso:
    def __init__(self, fixture, trocar=None):
        self._fixture = fixture
        self.pedidos: list[str] = []
        self._respostas = {
            DEPUTADOS: "deputados.json",
            DEPUTADAS: "deputadas.json",
            PERMANENTES: "orgaos.json",
            MEMBROS.format(2003): "membros_2003_1.json",
            MEMBROS.format(2003).replace("?", "?pagina=2&"): "membros_2003_2.json",
            MEMBROS.format(2006): "membros_2006.json",
        }
        self._trocar = trocar or {}

    def obter(self, url, cabecalhos=None):
        self.pedidos.append(url)
        assert cabecalhos == {"Accept": "application/json"}
        if url in self._trocar:
            return json.dumps(self._trocar[url]).encode()
        return self._fixture(f"camara_composicao/{self._respostas[url]}")


@pytest.fixture
def payload(fixture):
    [raw] = ConectorCamaraComposicao("camara_composicao", ClienteFalso(fixture)).fetch(DESDE)
    assert raw.source_id == "camara_composicao"
    return raw.payload


def test_os_513_com_genero_uf_e_foto(payload):
    deputados = payload["parlamentares"]
    assert payload["casa"] == "camara"
    assert len(deputados) == 513
    assert sum(d["genero"] == "feminino" for d in deputados) == 90
    assert sum(d["uf"] == "MG" for d in deputados) == 53
    aj = deputados[0]
    assert aj == {
        "id": "204549",
        "nome": "AJ Albuquerque",
        "partido": "PP",
        "uf": "CE",
        "genero": "masculino",
        "foto": "https://www.camara.leg.br/internet/deputado/bandep/204549.jpg",
        "url": "https://www.camara.leg.br/deputados/204549",
        "condicao": None,
        "desde": None,
        "bloco": None,
        "liderancas": [],
    }


def test_comissao_junta_as_paginas_e_separa_cargo_de_suplente(payload):
    ccjc, cdu = payload["comissoes"]
    assert (ccjc["sigla"], ccjc["tipo"], ccjc["url"]) == (
        "CCJC",
        "permanente",
        "https://www.camara.leg.br/CCJC",
    )
    # 100 na primeira página e 29 na segunda.
    assert len(ccjc["membros"]) == 129
    cargos = [m["cargo"] for m in ccjc["membros"] if m["cargo"]]
    assert cargos[0] == "Presidente"
    presidente = next(m for m in ccjc["membros"] if m["cargo"] == "Presidente")
    assert presidente["suplente"] is False
    assert sum(m["suplente"] for m in ccjc["membros"]) > 0
    assert cdu["sigla"] == "CDU" and cdu["membros"]
    # Todo membro está na lista dos deputados.
    ids = {d["id"] for d in payload["parlamentares"]}
    assert all(m["id"] in ids for c in payload["comissoes"] for m in c["membros"])


def test_quem_saiu_da_comissao_fica_de_fora(fixture):
    pagina = json.loads(fixture("camara_composicao/membros_2006.json"))
    saiu = pagina["dados"][0]
    pagina["dados"][0] = {**saiu, "dataFim": "2026-06-30"}
    cliente = ClienteFalso(fixture, trocar={MEMBROS.format(2006): pagina})
    [raw] = ConectorCamaraComposicao("camara_composicao", cliente).fetch(DESDE)
    cdu = raw.payload["comissoes"][1]
    assert len(cdu["membros"]) == len(pagina["dados"]) - 1


def test_lista_pela_metade_e_erro(fixture):
    metade = json.loads(fixture("camara_composicao/deputados.json"))
    metade["dados"] = metade["dados"][:300]
    cliente = ClienteFalso(fixture, trocar={DEPUTADOS: metade})
    with pytest.raises(RespostaInesperada):
        ConectorCamaraComposicao("camara_composicao", cliente).fetch(DESDE)


def test_vira_um_indicador(fixture):
    conector = ConectorCamaraComposicao("camara_composicao", ClienteFalso(fixture))
    [raw] = conector.fetch(DESDE)
    [item] = conector.parse(raw)
    assert item.tipo == "indicador"
    assert item.titulo == "Câmara dos Deputados: 513 deputados federais"
