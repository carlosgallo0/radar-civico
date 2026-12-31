from datetime import date
from html import escape

import pytest

from connectors.culturaliza import ConectorCulturaliza, GuiaMudou
from pipeline import cultura

GUIA = """<p>Separamos os rolês gratuitos.</p><h2>Sexta-feira (18)</h2>
<h3><span>Último Samba da Meia Noite do ano</span></h3><p>O samba encerra 2026.</p>
<p>Quando: sexta (18), às 23h59<br>
Onde: debaixo do Viaduto Santa Tereza (Centro)<br>
Entrada: evento de rua, aberto ao público</p>
<h3>Sessão da Meia-Noite exibe Veneno para as fadas</h3>
<p>Quando: de sexta (18) para sábado (19), a partir das 23h59<br>
Onde: Cine Humberto Mauro, no Palácio das Artes (Av. Afonso Pena, 1537, Centro)<br>
Entrada: gratuita, 1 ingresso por CPF</p>
<h2>Sábado (19) e domingo (20)</h2>
<h3>PeriFeira faz a última edição do ano</h3>
<p>Quando: sábado (19), das 14h às 20h; domingo (20), das 11h às 18h<br>
Onde: Bar Free People (Av. Bias Fortes, 1187, Lourdes)<br>
Entrada: R$ 5</p>
<h2>Quer mais rolês?</h2><p>Siga a gente.</p>"""
NOTA = """<h2>Moda e música</h2><p>Quando: 16 de janeiro de 2027 (sábado), a partir das 10h<br>
Onde: Usina de Cultura, Rua Dom Cabral, 765, Ipiranga, Belo Horizonte<br>Entrada: gratuita</p>"""
EXPOSICAO = """<p>Quando: até 3 de janeiro de 2027<br>Hora: diariamente, das 8h às 19h<br>
Onde: Centro Cultural SESIMINAS – Rua Padre Marinho, 60, Santa Efigênia/BH<br>
Quanto: Entrada gratuita</p>"""


def feed(*publicacoes):
    itens = "".join(
        f"<item><title>{titulo}</title><link>https://c.example/{n}/?utm=rss</link>"
        f"<pubDate>Fri, 18 Dec 2026 12:00:00 +0000</pubDate>"
        f"<content:encoded>{escape(corpo)}</content:encoded></item>"
        for n, (titulo, corpo) in enumerate(publicacoes)
    )
    return (
        '<rss xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>'
        f"{itens}</channel></rss>"
    )


def coletar(*publicacoes):
    class Cliente:
        def obter(self, url):
            return feed(*publicacoes).encode()

    return ConectorCulturaliza("culturaliza", Cliente()).fetch(None)


def test_guia_do_fim_de_semana():
    raws = coletar(("Rolês gratuitos em BH no fim de semana", GUIA))
    samba, sessao, feira = (r.payload for r in raws)
    assert raws[0].url == "https://c.example/0/#2026-12-18-último-samba-da-meia-noite-do-ano"
    assert samba == {
        "titulo": "Último Samba da Meia Noite do ano",
        "descricao": "Entrada: evento de rua, aberto ao público",
        "inicio": "2026-12-18",
        "fim": "2026-12-18",
        "hora": "23:59",
        "local": "Viaduto Santa Tereza - Centro",
        "formato": "show",
        "tipo": "",
        "gratis": True,
    }
    assert (sessao["inicio"], sessao["fim"], sessao["formato"]) == (
        "2026-12-18", "2026-12-18", "cinema",
    )  # fmt: skip
    assert (feira["inicio"], feira["fim"], feira["hora"]) == ("2026-12-19", "2026-12-20", "14:00")
    assert feira["local"] == "Bar Free People\nAv. Bias Fortes, 1187 - Lourdes"
    assert not feira["gratis"]


def test_nota_de_um_evento_so():
    nota, exposicao, guia = (
        ("Kayros Experience em 16 de janeiro", NOTA),
        ("Últimos dias da exposição", EXPOSICAO),
        ("O que curtir em BH", NOTA),  # não dá para saber o nome do evento
    )
    kayros, expo = (r.payload for r in coletar(nota, exposicao, guia))
    assert (kayros["titulo"], kayros["inicio"], kayros["hora"]) == (
        "Kayros Experience em 16 de janeiro", "2027-01-16", "10:00",
    )  # fmt: skip
    assert (expo["inicio"], expo["fim"], expo["hora"]) == ("2026-12-18", "2027-01-03", "08:00")
    assert expo["gratis"] and expo["descricao"] == "Entrada: gratuita"


def test_guia_ilegivel_e_erro():
    with pytest.raises(GuiaMudou):
        coletar(("Rolês gratuitos em BH", "<p>Em breve</p>"))
    with pytest.raises(GuiaMudou):
        coletar()
    assert coletar(("Outra notícia", "<p>Texto</p>")) == []


def test_o_que_a_agenda_ja_traz_nao_se_repete():
    linhas = [
        {"url": r.url, "payload": r.payload, "sumiu": False}
        for r in coletar(("Rolês gratuitos em BH no fim de semana", GUIA))
    ]
    guia = cultura.preparar_eventos(linhas, date(2026, 12, 18))
    assert [e["regioes"] for e in guia] == [["centro-sul"]] * 3
    agenda = [{**guia[0], "titulo": "Outro nome"}]  # mesma casa, dia e hora
    assert len(cultura.juntar_por_nome(agenda, guia)) == 3
