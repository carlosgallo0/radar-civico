import pytest

from connectors.cineart import CartazMudou
from connectors.cinemas import ConectorCinema

BELAS_ARTES = """
<h3>Funcionamento da Bilheteria</h3><p>Seg - Dom</p>
<h3>A Terra Do Meu Pai</h3>
<div><p><strong>SALA 1 - 14H00</strong></p><p>LEG</p></div>
<p>N&atilde;o recomendado para menores de 12 anos&#65279;</p>
<p>Pol&ocirc;nia, It&aacute;lia (2026) | Drama, Guerra - Dur: 1h22 | LEG</p>
<p>Dire&ccedil;&atilde;o: Fulano</p>
<h3>Outro Filme</h3><p>SALA 2 - 16H</p>
<p>Brasil (2026) | Drama - Dur: 1h33</p>
<h3>Agradecimento aos benfeitores</h3><p>Entrada livre</p>
"""
MINAS = """
<div class="programacao-swiper"><div class="filme-item">
<a href="https://minastenisclube.com.br/programacao/behemoth/" class="filme-link">
<h3 class="filme-titulo"> Behemoth- Uma Vida </h3></a>
<span class="genero"> Terror/Drama </span><span class="duracao">2h10</span>
</div></div>
"""


class ClienteFalso:
    def __init__(self, pagina):
        self.pagina = pagina

    def obter(self, url):
        return self.pagina.encode()


def test_belas_artes():
    raws = ConectorCinema("belas_artes", ClienteFalso(BELAS_ARTES)).fetch(None)
    filmes = [(r.payload["titulo"], r.payload["genero"], r.payload["classificacao"]) for r in raws]
    assert filmes == [
        ("A Terra do Meu Pai", "Drama, Guerra", "12"),
        ("Outro Filme", "Drama", None),
    ]
    assert raws[0].url == "https://www.belasartescine.com.br/?filme=a-terra-do-meu-pai"


def test_minas():
    conector = ConectorCinema("cinema_minas", ClienteFalso(MINAS))
    [raw] = conector.fetch(None)
    [item] = conector.parse(raw)
    assert (item.titulo, item.linha_fina) == ("Behemoth - Uma Vida", "Terror, Drama")
    assert (item.tipo, item.url) == (
        "evento",
        "https://minastenisclube.com.br/programacao/behemoth/",
    )


@pytest.mark.parametrize("cinema", ["belas_artes", "cinema_minas"])
def test_cartaz_vazio_avisa(cinema):
    with pytest.raises(CartazMudou):
        ConectorCinema(cinema, ClienteFalso("<p>oi</p>")).fetch(None)
