from datetime import date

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


def test_fetch_e_parse():
    conector = ConectorCineSantaTereza("cine_santa_tereza", ClienteFalso(PAGINA))
    raws = conector.fetch(None)
    assert len({r.url for r in raws}) == 3
    [item] = conector.parse(raws[0])
    assert (item.tipo, item.titulo) == ("evento", "Nossa Mãe")


def test_sem_sessoes_avisa():
    with pytest.raises(CartazMudou):
        ConectorCineSantaTereza("cine_santa_tereza", ClienteFalso("<p>oi</p>")).fetch(None)
