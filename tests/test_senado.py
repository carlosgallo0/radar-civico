import json
from datetime import UTC, date, datetime
from urllib.parse import parse_qs, urlsplit

import pytest

from connectors import senado
from connectors.leis import RespostaInesperada
from connectors.senado import ConectorSenado, situacao

DESDE = datetime(2026, 12, 8, tzinfo=UTC)


class ClienteFalso:
    def __init__(self, apresentados, deliberados):
        self.respostas = {"Apresentacao": apresentados, "Deliberacao": deliberados}
        self.pedidos = []

    def obter(self, url, cabecalhos=None):
        assert cabecalhos == {"Accept": "application/json"}
        consulta = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        self.pedidos.append(consulta)
        filtro = "Apresentacao" if "dataInicioApresentacao" in consulta else "Deliberacao"
        return self.respostas[filtro] if consulta["sigla"] == "PL" else b"[]"


@pytest.fixture
def cliente(fixture):
    return ClienteFalso(fixture("senado_apresentados.json"), fixture("senado_deliberados.json"))


@pytest.fixture(autouse=True)
def hoje(monkeypatch):
    monkeypatch.setattr(senado, "hoje_em_bh", lambda: date(2026, 12, 15))


def test_pede_apresentados_e_votados_na_semana_de_cada_tipo(cliente):
    ConectorSenado("senado", cliente).fetch(DESDE)
    filtros = [
        (p["sigla"], next(k for k in p if k.startswith("dataInicio"))) for p in cliente.pedidos
    ]
    assert filtros == [
        ("PL", "dataInicioApresentacao"), ("PL", "dataInicioDeliberacao"),
        ("PLP", "dataInicioApresentacao"), ("PLP", "dataInicioDeliberacao"),
        ("PEC", "dataInicioApresentacao"), ("PEC", "dataInicioDeliberacao"),
    ]  # fmt: skip
    assert cliente.pedidos[0]["dataInicioApresentacao"] == "2026-12-08"
    assert cliente.pedidos[0]["dataFimApresentacao"] == "2026-12-15"


def test_projeto_apresentado(cliente):
    conector = ConectorSenado("senado", cliente)
    raw = conector.fetch(DESDE)[0]
    assert raw.url == "https://www25.senado.leg.br/web/atividade/materias/-/materia/176769"
    assert raw.payload["situacao"] == "Aguardando recebimento de emendas"
    assert raw.payload["autores"] == [
        {"nome": "Senadora Leany Lemos", "partido": "PSB/DF", "parlamentar": True}
    ]
    [item] = conector.parse(raw)
    assert item.tipo == "proposicao"
    assert item.titulo.startswith("Projeto de lei 6.156/2026: Altera o art. 48 da Lei nº 9.394")


def test_projetos_votados(cliente):
    raws = {r.payload["numero"]: r.payload for r in ConectorSenado("senado", cliente).fetch(DESDE)}
    assert raws["781"]["situacao"] == "Aprovado, foi à Câmara"
    assert raws["781"]["data"] == "2026-12-11"  # a data do voto, não a de 2022
    assert raws["2238"]["situacao"] == "Virou lei"
    # "PL 2905/2022 (Substitutivo-CD)": o complemento não atrapalha.
    assert raws["2905"]["ano"] == "2022"
    assert raws["4606"]["autores"] == [
        {"nome": "Câmara dos Deputados", "partido": None, "parlamentar": False}
    ]


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("AGUARDANDO DESPACHO", "Aguardando despacho"),
        ("REMETIDA À SANÇÃO", "Aprovado, foi à sanção"),
        ("AGUARDANDO LEITURA EM PLENÁRIO", "Aguardando leitura em Plenário"),
        ("RETORNADA À CÂMARA DOS DEPUTADOS", "Retornada à Câmara dos Deputados"),
        (None, "Apresentado"),
    ],
)
def test_situacao(texto, esperado):
    assert situacao(texto) == esperado


def test_semana_sem_projetos_nao_e_erro():
    assert ConectorSenado("senado", ClienteFalso(b"[]", b"[]")).fetch(DESDE) == []


def test_resposta_irreconhecivel_e_erro():
    cliente = ClienteFalso(json.dumps({"erro": "manutencao"}).encode(), b"[]")
    with pytest.raises(RespostaInesperada):
        ConectorSenado("senado", cliente).fetch(DESDE)
