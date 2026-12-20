from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import pytest

from connectors.feeds import FeedSuspeito
from connectors.nytimes import CAPA, MUNDO, ConectorNytimes

AGORA = datetime.now(UTC).replace(microsecond=0)
RESUMO = "A summary that must stay whole. " * 20  # 640 letras: os outros feeds cortam em 400


class Cliente:
    def __init__(self, **feeds):
        self.feeds = feeds

    def obter(self, url):
        return self.feeds[{MUNDO: "mundo", CAPA: "capa"}[url]]


@pytest.fixture
def mundo(fixture):
    trocas = {
        "RESUMO_LONGO": RESUMO,
        "DATA_NOVA": format_datetime(AGORA - timedelta(hours=1)),
        "DATA_VELHA": format_datetime(AGORA - timedelta(days=5)),
    }
    texto = fixture("nytimes_mundo.xml").decode()
    for de, para in trocas.items():
        texto = texto.replace(de, para)
    return texto.encode()


def test_le_as_etiquetas_e_nao_muda_o_texto(mundo):
    conector = ConectorNytimes("nytimes", Cliente(mundo=mundo, capa=mundo))
    raw, _ = conector.fetch(AGORA - timedelta(days=7))
    assert raw.payload == {
        "titulo": "Leaders Meet in Beirut as Talks Resume",
        "linha_fina": RESUMO.strip(),
        "publicado_em": (AGORA - timedelta(hours=1)).isoformat(),
        "etiquetas": ["International Relations"],
        "nomes": ["beirut", "hezbollah", "nawaf salam", "salam"],
    }  # nem autor, nem foto
    [item] = conector.parse(raw)
    assert (item.tipo, item.linha_fina) == ("noticia", RESUMO.strip())


def test_junta_o_mundo_e_a_capa(mundo):
    outra = mundo.replace(b"beirut-talks", b"other-story")
    conector = ConectorNytimes("nytimes", Cliente(mundo=mundo, capa=outra))
    lidas = conector.fetch(AGORA)  # o feed inteiro, mesmo o publicado antes de `since`
    assert [r.url.rsplit("/")[-1] for r in lidas] == [
        "beirut-talks.html", "older-story.html", "other-story.html",
    ]  # fmt: skip


def test_feed_vazio_ou_parado_e_erro(mundo):
    parado = mundo.replace(
        format_datetime(AGORA - timedelta(hours=1)).encode(),
        format_datetime(AGORA - timedelta(days=5)).encode(),
    )
    for ruim in (b"<rss><channel/></rss>", parado):
        with pytest.raises(FeedSuspeito):
            ConectorNytimes("nytimes", Cliente(mundo=ruim, capa=mundo)).fetch(AGORA)
