import html
import json
from datetime import date

import pytest

from connectors.cineart import (
    CartazMudou,
    ConectorCineart,
    ler_cartaz,
    ler_estreias,
    semana_de_cinema,
)


def bloco(numero, titulo, genero="Drama", data=""):
    return f"""
    <div class="bloco-filme bloco-filme-em-breve">
      <span class="data">{data}</span>
      <a href="https://cineart.com.br/filme/{numero}"><img></a>
      <div class="titulo"><div class="text-titulo">{titulo}</div></div>
      <div class="infos-filme"><div class="genero"> {genero} </div>
        <div class="class-filme"><span class="classificacao-14">14</span></div></div>
    </div>"""


def cartaz():
    sessoes = [
        {
            "MOVIEID": 1,
            "CIDADE": "Belo Horizonte",
            "CINEMA": "Sala A",
            "TITULO": "Título inteiro é",
        },
        {"MOVIEID": 1, "CIDADE": "Contagem", "CINEMA": "Sala B", "TITULO": "Título inteiro é"},
        {"MOVIEID": 2, "CIDADE": "Pouso Alegre", "CINEMA": "Sala C", "TITULO": "Só no interior"},
    ]
    dados = html.escape(json.dumps(sessoes, separators=(",", ":")))
    return (
        f'<filter-prog :filter="{dados}"></filter-prog>'
        + bloco(1, "Título int...")
        + bloco(2, "Só no interior")
    )


class ClienteFalso:
    def __init__(self, paginas):
        self.paginas = paginas

    def obter(self, url):
        return self.paginas[url.rsplit("/", 1)[1]].encode()


def test_cartaz_usa_o_titulo_inteiro_e_so_a_grande_bh():
    assert ler_cartaz(cartaz()) == {
        "1": {"titulo": "Título inteiro é", "genero": "Drama", "classificacao": "14"}
    }


def test_estreias():
    pagina = bloco(1, "Futuro", data="07/01/2027") + bloco(2, "Sem data")
    assert ler_estreias(pagina) == {"1": "2027-01-07"}


@pytest.mark.parametrize(
    ("dia", "quinta"),
    [
        (date(2026, 12, 10), date(2026, 12, 10)),  # quinta
        (date(2026, 12, 16), date(2026, 12, 10)),  # quarta
        (date(2026, 12, 17), date(2026, 12, 17)),
    ],
)
def test_semana_de_cinema(dia, quinta):
    assert semana_de_cinema(dia) == quinta


def test_fetch_e_parse():
    paginas = {"em-cartaz": cartaz(), "em-breve": bloco(1, "x", data="07/01/2027")}
    conector = ConectorCineart("cineart", ClienteFalso(paginas))
    [raw] = conector.fetch(None)
    assert raw.url == "https://cineart.com.br/filme/1"
    assert raw.payload["estreia"] == "2027-01-07"
    [item] = conector.parse(raw)
    assert (item.tipo, item.titulo, item.linha_fina) == ("evento", "Título inteiro é", "Drama")


def test_cartaz_vazio_avisa():
    with pytest.raises(CartazMudou):
        ConectorCineart("cineart", ClienteFalso({"em-cartaz": "<p>oi</p>"})).fetch(None)
