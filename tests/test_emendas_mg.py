from datetime import UTC, date, datetime

import pytest

from connectors import emendas_mg
from connectors.emendas_mg import ConectorEmendasMG, PortalMudou, numero
from pipeline import emendas_mg as resumo

DESDE = datetime(2026, 12, 8, tzinfo=UTC)
ARQUIVO = "vw_sg_v2_ep_indic_recursos_tw.csv"


class ClienteFalso:
    def __init__(self, conjunto, indicacoes):
        self.conjunto, self.indicacoes = conjunto, indicacoes
        self.pedidos = []

    def obter(self, url, cabecalhos=None, maximo=None):
        self.pedidos.append((url, maximo))
        return self.indicacoes if url.endswith(ARQUIVO) else self.conjunto


@pytest.fixture
def cliente(fixture):
    return ClienteFalso(fixture("emendas_mg/conjunto.json"), fixture("emendas_mg/indicacoes.csv"))


def no_dia(monkeypatch, dia):
    monkeypatch.setattr(emendas_mg, "hoje_em_bh", lambda: dia)


def test_le_o_ano_corrente_pelo_arquivo_que_o_conjunto_aponta(cliente, monkeypatch):
    no_dia(monkeypatch, date(2026, 12, 15))
    [raw] = ConectorEmendasMG("emendas_mg", cliente).fetch(DESDE)
    assert cliente.pedidos[0] == (
        "https://dados.mg.gov.br/api/3/action/package_show?id=portal_emendas_estaduais",
        None,
    )
    assert cliente.pedidos[1][0].endswith(ARQUIVO)
    assert cliente.pedidos[1][1] > 40 * 1024 * 1024  # o arquivo tem uns 40 MB
    assert raw.url == "https://dados.mg.gov.br/dataset/portal_emendas_estaduais?ano=2026"
    assert raw.payload["ano"] == 2026
    assert len(raw.payload["emendas"]) == 14
    assert raw.payload["emendas"][0] == {
        "codigo": raw.payload["emendas"][0]["codigo"],
        "parlamentar": "SARGENTO RODRIGUES",
        "cidade": "BELO HORIZONTE",
        "beneficiario": "FUNDO MUNICIPAL DE SAUDE",
        "tipo": "FUNDO MUNICIPAL DE SAÚDE",
        "area": "SAÚDE",
        "valor": 300000.0,
        "pago": 300000.0,
        "impedida": False,
    }
    assert sum(e["impedida"] for e in raw.payload["emendas"]) == 1


def test_no_comeco_do_ano_fica_o_anterior(cliente, monkeypatch):
    no_dia(monkeypatch, date(2027, 1, 5))
    [raw] = ConectorEmendasMG("emendas_mg", cliente).fetch(DESDE)
    assert raw.payload["ano"] == 2026


def test_sem_o_arquivo_das_indicacoes_e_erro(fixture):
    conjunto = fixture("emendas_mg/conjunto.json").replace(
        "Emendas Estaduais - Indicações".encode(), b"Outro arquivo"
    )
    with pytest.raises(PortalMudou):
        ConectorEmendasMG("emendas_mg", ClienteFalso(conjunto, b"")).fetch(DESDE)


def test_arquivo_sem_as_colunas_e_erro(fixture):
    cliente = ClienteFalso(fixture("emendas_mg/conjunto.json"), b"a;b\n1;2\n")
    with pytest.raises(PortalMudou):
        ConectorEmendasMG("emendas_mg", cliente).fetch(DESDE)


@pytest.mark.parametrize(
    ("texto", "valor"), [("180000,0", 180000.0), ("83948,5", 83948.5), ("", 0)]
)
def test_numero(texto, valor):
    assert numero(texto) == valor


def test_resumo_de_bh_e_de_minas(cliente, monkeypatch):
    no_dia(monkeypatch, date(2026, 12, 15))
    [raw] = ConectorEmendasMG("emendas_mg", cliente).fetch(DESDE)
    dados = resumo.preparar([{"payload": raw.payload}])

    bh = dados["bh"]
    assert (bh["ano"], bh["total"], bh["pago"], bh["impedido"]) == (
        2026, 1_515_000, 680_000, 180_000,
    )  # fmt: skip
    assert [(b["nome"], b["valor"]) for b in bh["destino"]] == [
        ("Prefeitura", 700_000), ("Saúde da Prefeitura", 480_000),
        ("Escolas estaduais", 200_000), ("Órgãos públicos", 135_000),
    ]  # fmt: skip
    assert bh["quem"][0]["nome"] == "Mario Henrique Caixa"
    assert [p["nome"] for p in bh["quem"][0]["partes"]] == ["Administração", "Desporto e lazer"]
    assert [b["nome"] for b in bh["areas"]][:2] == ["Administração", "Saúde"]

    mg = dados["mg"]
    assert mg["total"] == 1_515_000 + 420_000 + 10_000 + 100_000 + 83_948 + 100_000
    nomes = [b["nome"] for b in mg["destino"]]
    assert nomes[0] == "Belo Horizonte"
    assert "São João del Rei" in nomes and "Montes Claros" in nomes


@pytest.mark.parametrize(
    ("nome", "esperado"),
    [
        ("BLOCO MINAS EM FRENTE", "Bloco Minas em Frente"),
        ("BLOCO AVANCA MINAS", "Bloco Avança Minas"),
        ("ZÉ GUILHERME", "Zé Guilherme"),
    ],
)
def test_nome_de_quem_indicou(nome, esperado):
    assert resumo.parlamentar({"parlamentar": nome}) == esperado


def test_sem_dados_nao_mostra_nada():
    assert resumo.preparar([]) == {}
