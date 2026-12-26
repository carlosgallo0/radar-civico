import pytest

from connectors.cmbh_vereadores import (
    BLOCOS,
    LISTA,
    ConectorCmbhVereadores,
    chave,
    juntar_blocos,
    ler_blocos,
    ler_lista,
    liderancas,
)
from connectors.leis import RespostaInesperada


@pytest.fixture
def pagina(fixture):
    return lambda nome: fixture(f"cmbh_vereadores/{nome}").decode("utf-8")


def test_le_os_41_vereadores_com_partido_e_foto(pagina):
    vereadores = ler_lista(pagina("lista.html"))
    assert len(vereadores) == 41
    assert vereadores[0] == {
        "nome": "Arruda",
        "url": "https://www.cmbh.mg.gov.br/vereadores/arruda",
        "partido": "REPUBLICANOS",
        "foto": "https://www.cmbh.mg.gov.br/sites/default/files/styles/vereador/public/arruda_0.jpg?itok=fcFnnzYf",
        "bloco": None,
        "liderancas": [],
    }
    # O endereço vem com o acento por extenso, não "%C3%A1".
    claudio = next(v for v in vereadores if v["nome"] == "Cláudio do Mundo Novo")
    assert claudio["url"].endswith("/vereadores/cláudio-do-mundo-novo")


def test_lista_pela_metade_e_erro(pagina):
    html = pagina("lista.html")
    corte = html.index('<div class="vereador">', 20_000)
    with pytest.raises(RespostaInesperada):
        ler_lista(html[:corte])


def test_blocos_e_liderancas(pagina):
    vereadores = ler_lista(pagina("lista.html"))
    juntar_blocos(vereadores, ler_blocos(pagina("blocos.html")))
    por_nome = {v["nome"]: v for v in vereadores}
    assert por_nome["Bruno Miranda"]["bloco"] == "BH Democrática"
    assert por_nome["Bruno Miranda"]["liderancas"] == [
        "Vice-líder do Bloco BH Democrática",
        "Líder de Governo",
    ]
    # Fora de bloco, a bancada do partido; e a Bancada Feminina, que atravessa os partidos.
    assert por_nome["Janaina Cardoso"]["bloco"] is None
    assert por_nome["Janaina Cardoso"]["liderancas"] == [
        "Líder da Bancada UNIÃO",
        "Líder da Bancada Feminina",
    ]
    # Na página de blocos, o endereço dele está errado ("bruno-petralva"): vale o nome.
    assert por_nome["Dr. Bruno Pedralva"]["partido"] == "PT"


def test_pagina_de_blocos_que_mudou_e_erro():
    with pytest.raises(RespostaInesperada):
        ler_blocos("<html><body><p>Em manutenção</p></body></html>")


@pytest.mark.parametrize(
    ("cargo", "grupo", "esperado"),
    [
        (None, "Bloco X", []),
        ("Líder do Bloco", "Bloco BH Democrática", ["Líder do Bloco BH Democrática"]),
        ("Vice-Líder da Bancada", "Bancada PSOL", ["Vice-líder da Bancada PSOL"]),
    ],
)
def test_liderancas(cargo, grupo, esperado):
    assert liderancas(cargo, grupo) == esperado


def test_chave_ignora_acento_e_pontuacao():
    assert chave("Dra. Michelly  Siqueira") == "dra michelly siqueira"
    assert chave("Loíde Gonçalves") == chave("LOIDE GONCALVES")


class ClienteFalso:
    def __init__(self, pagina):
        self.pagina, self.pedidos = pagina, []

    def obter(self, url):
        self.pedidos.append(url)
        return self.pagina("lista.html" if url == LISTA else "blocos.html").encode()


def test_coleta_uma_lista_com_tudo(pagina):
    cliente = ClienteFalso(pagina)
    conector = ConectorCmbhVereadores("cmbh_vereadores", cliente)
    [raw] = conector.fetch(None)
    assert cliente.pedidos == [LISTA, BLOCOS]
    assert raw.url == LISTA
    assert len(raw.payload["vereadores"]) == 41
    [item] = conector.parse(raw)
    assert item.tipo == "indicador"
    assert item.titulo == "Vereadores de BH (41)"
