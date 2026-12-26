from datetime import UTC, datetime
from pathlib import Path

import pytest

from connectors.casas import CASAS, AgendaMudou, ConectorCasa

FIXTURES = Path(__file__).parent / "fixtures"


class ClienteFalso:
    def __init__(self, pagina):
        self.pagina = pagina

    def obter(self, url):
        return self.pagina


def conector(casa, pagina=None):
    if pagina is None:
        pagina = (FIXTURES / f"{casa}.html").read_bytes()
    return ConectorCasa(casa, ClienteFalso(pagina), **CASAS[casa])


def coletar(casa):
    return conector(casa).fetch(datetime(2026, 12, 10, tzinfo=UTC))


@pytest.mark.parametrize("casa", CASAS)
def test_pagina_sem_eventos_avisa(casa):
    with pytest.raises(AgendaMudou):
        conector(casa, b"<html></html>").fetch(datetime(2026, 12, 10, tzinfo=UTC))


@pytest.mark.parametrize("casa", CASAS)
def test_vira_item(casa):
    for raw in coletar(casa):
        [item] = conector(casa).parse(raw)
        assert (item.tipo, item.titulo, item.url) == ("evento", raw.payload["titulo"], raw.url)


def test_clube_de_jazz():
    sosa, escola = coletar("clube_de_jazz")
    assert sosa.url == (
        "https://clubedejazzdocafe.com/shows/2026-12-11-soy-sosa-livia-itaborahy/#2026-12-11"
    )
    assert sosa.payload == {
        "titulo": "SOY SOSA",
        "descricao": "uma homenagem a Mercedes Sosa com Livia Itaborahy · "
        "Música Latino-Americana · Vocal",
        "inicio": "2026-12-11",
        "fim": "2026-12-11",
        "hora": "21:00",
        "local": "Clube de Jazz do Café com Letras",
        "formato": "show",
        "tipo": "",
        "gratis": False,
    }
    assert (escola.payload["hora"], escola.payload["formato"]) == ("13:30", "curso")


def test_clube_de_jazz_ignora_evento_fechado():
    assert "Evento Fechado" not in [r.payload["titulo"] for r in coletar("clube_de_jazz")]


def test_cafe_com_letras():
    piano, choro, livro = coletar("cafe_com_letras")
    assert piano.url.endswith("/artistas/emilio-castilho/#2026-12-13")
    assert piano.payload["titulo"] == "Emílio Castilho"
    assert (piano.payload["inicio"], piano.payload["hora"]) == ("2026-12-13", "18:30")
    assert [e.payload["gratis"] for e in (piano, choro, livro)] == [False, True, False]
    assert [e.payload["formato"] for e in (piano, livro)] == ["show", "leitura"]


def test_cafe_com_letras_busca_a_foto_na_pagina_do_evento():
    class Cliente(ClienteFalso):
        def obter(self, url):
            if "emilio" in url:
                return b'<figure class="foto"><img src="/img/destaques/e-720.webp"></figure>'
            if "/artistas/" in url:
                raise OSError("fora do ar")
            return self.pagina

    casa = ConectorCasa(
        "cafe_com_letras",
        Cliente((FIXTURES / "cafe_com_letras.html").read_bytes()),
        **CASAS["cafe_com_letras"],
    )
    piano, choro, _ = casa.fetch(datetime(2026, 12, 10, tzinfo=UTC))
    assert piano.payload["foto"] == "https://www.cafecomletras.com.br/img/destaques/e-720.webp"
    assert "foto" not in choro.payload


def test_teatro_feluma_ignora_evento_sem_data():
    danca, sarau = coletar("teatro_feluma")
    assert danca.url == "https://bileto.sympla.com.br/event/131135#2026-12-11"
    assert (danca.payload["inicio"], danca.payload["hora"]) == ("2026-12-11", "20:00")
    assert (sarau.payload["inicio"], sarau.payload["hora"]) == ("2027-03-13", None)
    assert [e.payload["formato"] for e in (danca, sarau)] == ["espetaculo", "sarau"]


def test_teatro_feluma_em_recesso_nao_e_erro():
    pagina = "<html><main><h2>PROGRAMAÇÃO</h2><p>Nenhum evento encontrado!</p></main></html>"
    vazio = conector("teatro_feluma", pagina.encode()).fetch(datetime(2026, 12, 24, tzinfo=UTC))
    assert vazio == []
