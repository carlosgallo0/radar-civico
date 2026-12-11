from datetime import UTC, datetime

from selectolax.lexbor import LexborHTMLParser as HTMLParser

from connectors.cinemas import ler_minas
from connectors.imagens import LEITORES, foto, foto_do_bloco
from connectors.palacio_artes import ler_fotos
from pipeline import exportar, fontes

BASE = "https://casa.example/agenda"
ITEM = """<?xml version="1.0"?><rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/"
 xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel><item><title>T</title>
 <link>https://fonte.example/noticia</link><pubDate>{data}</pubDate>{resto}</item></channel></rss>"""


class ClienteFalso:
    def __init__(self, conteudo):
        self.conteudo = conteudo

    def obter(self, url):
        return self.conteudo.encode()


def coletar(fonte_id, resto):
    fonte = next(f for f in fontes.carregar() if f.id == fonte_id)
    data = datetime.now(UTC).strftime("%a, %d %b %Y %H:%M:%S +0000")
    feed = ITEM.format(data=data, resto=resto)
    conector = fontes.criar_conector(fonte, ClienteFalso(feed))
    return conector.fetch(datetime(2026, 1, 1, tzinfo=UTC))[0].payload


def test_endereco_relativo_e_credito():
    assert foto("/a.jpg", BASE, "Foto: Fulana") == {
        "foto": "https://casa.example/a.jpg",
        "foto_credito": "Fulana",
    }
    assert foto("data:image/svg+xml;base64,x", BASE) == {}
    assert foto("javascript:alert(1)", BASE) == {}
    assert foto(None, BASE) == {}


def test_carregamento_tardio():
    bloco = HTMLParser('<div><img src="data:x" data-src="/b.jpg" title="Um título"></div>').body
    assert foto_do_bloco(bloco, "img", BASE) == {
        "foto": "https://casa.example/b.jpg",
        "foto_credito": None,
    }


def test_agencia_minas():
    midia = '<media:content url="https://fonte.example/f.jpg" medium="image"/>'
    payload = coletar("agencia_minas", midia)
    assert (payload["foto"], payload["foto_credito"]) == (
        "https://fonte.example/f.jpg",
        "Agência Minas",
    )
    corpo = (
        "<content:encoded><![CDATA[<span>Crédito: DER-MG / Divulgação</span>]]></content:encoded>"
    )
    assert coletar("agencia_minas", midia + corpo)["foto_credito"] == "DER-MG / Divulgação"


def test_agencia_brasil_so_com_assinatura_da_casa():
    def descricao(credito):
        img = f'<img src="https://i.example/f.jpg?itok=1" title="{credito}" />'
        return f"<description><![CDATA[{img}]]></description>"

    assert "foto" in coletar("agencia_brasil", descricao("Fulano/Agência Brasil"))
    assert "foto" not in coletar("agencia_brasil", descricao("Reuters/Proibida reprodução"))


def test_jornal_fica_sem_foto():
    midia = '<media:content url="https://fonte.example/f.jpg" medium="image"/>'
    assert set(LEITORES) == {"agencia_minas", "agencia_brasil"}
    assert "foto" not in coletar("o_fator", midia)


def test_poster_do_minas():
    html = """<div class="programacao-swiper"><div class="filme-item">
    <a href="https://m.example/behemoth/" class="filme-link"><div class="filme-poster">
    <img src="data:x" data-src="https://m.example/p.jpg"></div>
    <h3 class="filme-titulo">Behemoth</h3></a></div></div>"""
    [(_, filme)] = ler_minas(HTMLParser(html))
    assert filme["foto"] == "https://m.example/p.jpg"


def test_imagem_do_palacio():
    pagina = (
        '<div class="post-7 evento x"><a><img width="9" src="https://p.example/a.png"></a></div>'
    )
    assert ler_fotos(pagina) == {"7": "https://p.example/a.png"}


def test_crime_nao_ganha_foto():
    noticia = {
        "titulo": "Homem é preso por homicídio em BH", "linha_fina": None,
        "url": "https://x.example/1", "source_id": "agencia_minas",
        "publicado_em": datetime.now(UTC), "instancias": ["mg"],
    }  # fmt: skip
    fotos = {noticia["url"]: {"foto": "https://x.example/f.jpg", "foto_credito": "Fulana"}}
    pronta = exportar.preparar_noticia(noticia, fotos)
    assert (pronta["tema"], pronta["foto"]) == ("ocorrencias", None)
    outra = exportar.preparar_noticia({**noticia, "titulo": "Governo inaugura escola"}, fotos)
    assert (outra["foto"], outra["credito"]) == ("https://x.example/f.jpg", "Fulana")
