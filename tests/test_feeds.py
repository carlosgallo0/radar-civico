from datetime import UTC, datetime

import pytest

from connectors.base import url_canonica
from connectors.feeds import ConectorFeeds, FeedSuspeito, texto_limpo

DESDE = datetime(2026, 12, 8, tzinfo=UTC)
SEMPRE = 365 * 100  # desliga a checagem de feed parado, que depende da data de hoje


class ClienteFalso:
    def __init__(self, conteudo):
        self.conteudo = conteudo

    def obter(self, url):
        return self.conteudo


def conector(conteudo, **opcoes):
    opcoes = {"max_dias_sem_novidade": SEMPRE, **opcoes}
    return ConectorFeeds("teste", ["https://jornal.example/feed"], ClienteFalso(conteudo), **opcoes)


def test_rss(fixture):
    c = conector(fixture("wordpress.xml"))
    raws = c.fetch(DESDE)
    assert len(raws) == 1  # a antiga e a sem link ficam de fora
    [item] = c.parse(raws[0])
    assert item.titulo == "Câmara de BH aprova ‘plano’ de teste"
    assert item.linha_fina == "Primeiro parágrafo. Segundo – parágrafo."
    assert item.url == "https://jornal.example/politica/plano-de-teste/"
    assert item.publicado_em == datetime(2026, 12, 10, 12, 3, 2, tzinfo=UTC)


def test_nao_guarda_texto_completo_nem_autor(fixture):
    [raw] = conector(fixture("wordpress.xml")).fetch(DESDE)
    assert "TEXTO COMPLETO" not in str(raw.payload)
    assert "Fulana" not in str(raw.payload)


def test_sitemap_filtra_por_secao(fixture):
    c = conector(fixture("sitemap.xml"), formato="sitemap", secoes=["politica"])
    [raw] = c.fetch(DESDE)
    [item] = c.parse(raw)
    assert item.titulo == "Matéria de política"
    assert item.publicado_em == datetime(2026, 12, 10, 12, 18, 52, tzinfo=UTC)


def test_feed_repetido_nao_duplica(fixture):
    c = conector(fixture("wordpress.xml"))
    c._feeds = c._feeds * 2
    assert len(c.fetch(DESDE)) == 1


def test_feed_vazio_ou_pagina_html_e_erro():
    with pytest.raises(FeedSuspeito):
        conector(b"<html><body>Pagina nao encontrada</body></html>").fetch(DESDE)


def test_feed_parado_e_erro(fixture):
    parado = fixture("wordpress.xml").replace(b"2026", b"2020")
    with pytest.raises(FeedSuspeito, match="10/12/2020"):
        conector(parado, max_dias_sem_novidade=7).fetch(DESDE)


def test_hash_do_raw_muda_com_o_titulo_e_o_do_item_nao(fixture):
    original = fixture("wordpress.xml")
    c1, c2 = conector(original), conector(original.replace(b"aprova", b"rejeita"))
    [r1], [r2] = c1.fetch(DESDE), c2.fetch(DESDE)
    assert r1.hash != r2.hash
    assert c1.parse(r1)[0].hash == c2.parse(r2)[0].hash


def test_url_canonica():
    assert url_canonica("HTTPS://Site.com/A?utm_source=x&id=1#topo") == "https://site.com/A?id=1"


def test_texto_limpo_corta_em_palavra_inteira():
    assert texto_limpo("uma frase comprida", 12) == "uma frase…"


def test_sem_linha_fina(fixture):
    [raw] = conector(fixture("wordpress.xml"), sem_linha_fina=True).fetch(DESDE)
    assert raw.payload["linha_fina"] is None


def test_pula_categoria():
    feed = b"""<rss><channel>
      <item><title>News</title><link>https://x.example/1</link><category>English</category></item>
      <item><title>Noticia</title><link>https://x.example/2</link></item>
    </channel></rss>"""
    raws = conector(feed, pular_categorias=["English"]).fetch(DESDE)
    assert [r.url for r in raws] == ["https://x.example/2"]


def test_feed_que_pode_vir_vazio():
    vazio = b"<?xml version='1.0'?><rss><channel><title>X</title></channel></rss>"
    assert conector(vazio, pode_vir_vazio=True).fetch(DESDE) == []
    with pytest.raises(FeedSuspeito):
        conector(b"<html>erro</html>", pode_vir_vazio=True).fetch(DESDE)


def test_secao_mais_funda():
    feed = b"""<rss><channel>
      <item><title>Materia</title><link>https://x.example/noticias/materias/1</link></item>
      <item><title>Audio</title><link>https://x.example/noticias/audios/2</link></item>
    </channel></rss>"""
    raws = conector(feed, secoes=["noticias/materias"]).fetch(DESDE)
    assert [r.url for r in raws] == ["https://x.example/noticias/materias/1"]
