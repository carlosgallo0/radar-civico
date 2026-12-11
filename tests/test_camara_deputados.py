import json
from datetime import UTC, datetime
from urllib.parse import parse_qs, urlsplit

import pytest

from connectors.camara_deputados import ConectorCamaraDeputados
from connectors.leis import RespostaInesperada

DESDE = datetime(2026, 12, 8, tzinfo=UTC)
API = "https://dadosabertos.camara.leg.br/api/v2"
DEPUTADOS = [{"uri": f"{API}/deputados/1", "siglaPartido": "PXX", "siglaUf": "MG"}]
AUTORES = [
    {"uri": f"{API}/deputados/2", "nome": "Beltrano", "codTipo": 10000, "ordemAssinatura": 2,
     "proponente": 1},
    {"uri": f"{API}/deputados/1", "nome": "Fulana", "codTipo": 10000, "ordemAssinatura": 1,
     "proponente": 1},
    {"uri": f"{API}/orgaos/9", "nome": "Apoiador", "codTipo": 1, "ordemAssinatura": 3,
     "proponente": 0},
]  # fmt: skip


class ClienteFalso:
    def __init__(self, legislacao, projetos=True):
        self.legislacao, self.projetos = legislacao, projetos

    def obter(self, url):
        if "/legislacao/busca" in url:
            return self.legislacao
        return json.dumps({"dados": self._dados(url)}).encode()

    def _dados(self, url):
        partes = urlsplit(url)
        if partes.path.endswith("/deputados"):
            return DEPUTADOS
        if partes.path.endswith("/autores"):
            return AUTORES
        if partes.path.endswith("/temas"):
            return [{"tema": "Saúde"}, {"tema": "Educação"}]
        sigla = parse_qs(partes.query)["siglaTipo"][0]
        projeto = {
            "id": 7, "siglaTipo": sigla, "numero": 6248, "ano": 2026,
            "ementa": "Institui o programa de teste.", "dataApresentacao": "2026-12-10T17:47",
        }  # fmt: skip
        return [projeto] if self.projetos else []


@pytest.fixture
def raws(fixture):
    cliente = ClienteFalso(fixture("camara_legislacao.html"))
    return ConectorCamaraDeputados("camara_deputados", cliente).fetch(DESDE)


def test_projeto(raws):
    raw = raws[0]
    assert raw.url.endswith("/fichadetramitacao?idProposicao=7")
    assert raw.payload["temas"] == ["Educação", "Saúde"]
    # Na ordem em que assinaram, e só quem propôs. Quem já saiu da Câmara fica sem partido.
    assert raw.payload["autores"] == [
        {"nome": "Fulana", "partido": "PXX/MG", "parlamentar": True},
        {"nome": "Beltrano", "partido": None, "parlamentar": True},
    ]
    [item] = ConectorCamaraDeputados("camara_deputados", None).parse(raw)
    assert item.tipo == "proposicao"
    assert item.titulo == "Projeto de lei 6.248/2026: Institui o programa de teste."


def test_lei(raws):
    raw = next(r for r in raws if r.payload["sigla"] == "LEI")
    assert raw.payload["ementa"] == "Institui a política de teste."
    assert raw.payload["data"] == "2026-12-09"
    [item] = ConectorCamaraDeputados("camara_deputados", None).parse(raw)
    assert (item.tipo, item.titulo) == ("lei", "Lei 15.580/2026: Institui a política de teste.")


def test_mes_sem_cedilha_no_endereco(raws):
    assert "2026-03-30" in {r.payload["data"] for r in raws}


def test_busca_todos_os_tipos(raws):
    assert {r.payload["sigla"] for r in raws} == {
        "PL", "PLP", "PEC", "MPV", "LEI", "LCP", "EMC", "DEC",
    }  # fmt: skip


def test_sem_projetos_ou_sem_leis_e_erro(fixture):
    for cliente in (
        ClienteFalso(fixture("camara_legislacao.html"), projetos=False),
        ClienteFalso(b"<html></html>"),
    ):
        with pytest.raises(RespostaInesperada):
            ConectorCamaraDeputados("camara_deputados", cliente).fetch(DESDE)
