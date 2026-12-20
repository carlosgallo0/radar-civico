from datetime import date
from pathlib import Path

import pytest

from connectors.cine_santa_tereza import ConectorCineSantaTereza, ler_sessoes
from connectors.cineart import CartazMudou

PAGINA = """
<p>Programa&ccedil;&atilde;o</p><p><strong>2/12, quarta, 18h</strong> - Abertura<br>
<strong>Nossa M&atilde;e</strong><br>(Andr&eacute; | Brasil | 2023 | 27 min)<br>Sinopse.</p>
<p>16/12, quarta, 16h30<br /><strong>Um Conto</strong> - Os Fantasmas (A Carol | EUA | 96 min | Dub)
</p><p>O filme conta (de novo) a hist&oacute;ria.</p>
<p>3/1, domingo,16h<br>Primeiro<br>(A | Brasil | 20 min)</p><p>Segundo<br>(B | Brasil | 5 min)</p>
<p>4/1, segunda, 19h<br>Sess&atilde;o surpresa</p>
"""


class ClienteFalso:
    def __init__(self, pagina):
        self.pagina = pagina

    def obter(self, url):
        return self.pagina.encode()


def test_sessoes():
    sessoes = list(ler_sessoes(PAGINA, date(2026, 12, 10)))
    assert [(s["titulo"], s["inicio"], s["hora"]) for s in sessoes] == [
        ("Nossa Mãe", "2026-12-02", "18:00"),
        ("Um Conto - Os Fantasmas", "2026-12-16", "16:30"),
        ("Primeiro e mais 1", "2027-01-03", "16:00"),
    ]
    assert [s["ano"] for s in sessoes] == [2023, None, None]
    assert sessoes[0]["gratis"] and sessoes[0]["local"] == "Cine Santa Tereza"


def test_titulo_original_so_quando_a_ficha_traz():
    pagina = (Path(__file__).parent / "fixtures/cine_santa_tereza.html").read_text(encoding="utf-8")
    sessoes = ler_sessoes(pagina, date(2026, 12, 10))
    assert {s["titulo"]: (s["titulo_original"], s["ano"]) for s in sessoes} == {
        "O Expresso Polar": ("Polar Express", 2004),
        "Um Conto de Natal - Os Fantasmas de Scrooge": ("A Christmas Carol", 2009),
        "Edward, Mãos de Tesoura": (None, 1990),
        "Primavera para Pasolini": (None, 2026),
        "Ciclo": (None, 2026),
        "Para os guardados": (None, 2025),
        "Marcel, o Papai Noel e o Pequeno Entregador de Pizzas": (
            "Marcel, le Père Noël et le petit livreur de pizzas",
            2023,
        ),
    }


def test_fetch_e_parse():
    conector = ConectorCineSantaTereza("cine_santa_tereza", ClienteFalso(PAGINA))
    raws = conector.fetch(None)
    assert len({r.url for r in raws}) == 3
    [item] = conector.parse(raws[0])
    assert (item.tipo, item.titulo) == ("evento", "Nossa Mãe")


def test_sem_sessoes_avisa():
    with pytest.raises(CartazMudou):
        ConectorCineSantaTereza("cine_santa_tereza", ClienteFalso("<p>oi</p>")).fetch(None)
