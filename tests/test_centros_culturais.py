from datetime import date, datetime

import pytest
from selectolax.lexbor import LexborHTMLParser

from connectors import centros_culturais as cc
from connectors.agenda_bh import AgendaMudou
from pipeline import cultura, regioes

# As duas maneiras de escrever a página: título em parágrafo negrito, com <br>, ou em <h3> e lista.
PARAGRAFOS = """
<h2><span>Destaque do Mês</span></h2>
<p><strong>Sábado Cultural</strong></p>
<p>Feira, brincadeiras e oficinas, com apresentação de teatro.</p>
<p>9h às 16h – Mostra<br>15h às 17h – Oficina de Carimbó</p>
<p><strong>Classificação indicativa:</strong> livre<br>
   <strong>Público:</strong> livre<br><span>Dia 12, sábado, das 9h às 16h</span></p><hr>
<h2>Artes Cênicas</h2>
<p><strong>Expedição Reversa – FALTA SINOPSE (omitível: sinopse)</strong></p>
<p>Oficina. Não se aplica.</p>
<p><strong>Público:</strong> livre<br>Dia 11, sexta, das 14h às 16h</p>
<p><strong>A Rua como Palco</strong></p>
<p>A oficina envolve jogos teatrais. Inscrições: alguem@exemplo.com</p>
<p><strong>Público:</strong> adulto<br>De 8 a 12/12, terça a sábado, das 19h às 22h</p>
<p><strong>Laboratório de Dança</strong></p>
<p>Ritmos latinos.</p>
<p><strong>Público:</strong> adulto<br>Dias 1º e 15, terças, às 18h; dia 19, sábado, às 9h</p>
<p><strong>Forró</strong></p>
<p>Aula.</p>
<p><strong>Público:</strong> adulto<br>Segundas, das 20h às 22h</p>
"""
LISTA = """
<h2>MÚSICA</h2>
<h3>Roda do Aprendiz</h3><p>Roda de choro aberta.</p>
<ul><li><strong>Público: </strong>juvenil</li><li>Dia 12, sábado, das 10h30 às 12h</li></ul>
<h3>Dia trocado</h3><p>Novembro ficou na página.</p>
<ul><li><strong>Público: </strong>livre</li><li>Dia 12, quinta, às 10h</li></ul>
<h3>Arte da Saúde</h3><p>Para crianças do programa.</p>
<ul><li>Inscrições: encaminhamento pelo Centro de Saúde</li><li>Dia 10, quinta, às 9h</li></ul>
"""


def pagina(corpo, gratis=True):
    entrada = '<div class="field--name-field-entrada-social">Gratuito</div>' if gratis else ""
    return f"""<div class="listing-description"><div class="field--name-body">{corpo}</div></div>
        {entrada}"""


def ler(corpo, titulo="Programação de Dezembro - Centro Cultural Urucuia", fim=date(2026, 12, 31)):
    return list(cc.ler_programacao(LexborHTMLParser(pagina(corpo)), titulo, fim))


def test_uma_atividade_por_dia():
    lidas = ler(PARAGRAFOS)
    assert [(a["titulo"], a["inicio"][8:], a["fim"][8:], a["hora"]) for a in lidas] == [
        ("Sábado Cultural", "12", "12", "09:00"),
        ("Expedição Reversa", "11", "11", "14:00"),
        ("A Rua como Palco", "08", "12", "19:00"),
        ("Laboratório de Dança", "01", "01", "18:00"),
        ("Laboratório de Dança", "15", "15", "18:00"),
        ("Laboratório de Dança", "19", "19", "09:00"),
    ]
    formatos = [a["formato"] for a in lidas]
    assert formatos == ["evento-de-rua", "espetaculo", "oficina", "oficina", "oficina", "oficina"]


def test_descricao_sem_recado_nem_email():
    lidas = {a["titulo"]: a["descricao"] for a in ler(PARAGRAFOS)}
    assert lidas["Expedição Reversa"] is None
    assert "@" not in lidas["A Rua como Palco"]
    assert lidas["Laboratório de Dança"] == "Ritmos latinos."


def test_dia_que_nao_bate_e_atividade_fechada_ficam_de_fora():
    assert ler(LISTA) == [
        {
            "titulo": "Roda do Aprendiz",
            "descricao": "Roda de choro aberta.",
            "inicio": "2026-12-12",
            "fim": "2026-12-12",
            "hora": "10:30",
            "formato": "show",
        }
    ]


def test_o_ano_vem_do_periodo_e_nao_do_titulo():
    titulo = "Programação Dezembro 2025 - Centro Cultural Liberalino Alves de Oliveira"
    assert ler(LISTA, titulo)[0]["inicio"] == "2026-12-12"
    assert ler(LISTA, titulo, date(2027, 1, 3))[0]["inicio"] == "2026-12-12"


def bloco(titulo, slug):
    return f"""<div class="listing-block">
      <h3 class="title"><a href="/2026/eventos/oficina/cultural/{slug}">{titulo}</a></h3>
      <div class="date-event">Hoje até 31/12/2026</div><div class="description">Mês</div>
      <span data-local="Rua W-3, 500 - Pongelupe, Belo Horizonte"></span></div>"""


class ClienteFalso:
    def __init__(self, lista, corpo):
        self.lista, self.corpo, self.pedidos = lista, corpo, []

    def obter(self, url):
        self.pedidos.append(url)
        return (self.lista if "eventos?" in url else self.corpo).encode()


@pytest.fixture
def relogio(monkeypatch):
    class Relogio(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 10, 12, tzinfo=tz)

    monkeypatch.setattr(cc, "datetime", Relogio)


def test_fetch_ate_o_site(relogio):
    lista = bloco("Programação de Dezembro - Centro Cultural Urucuia", "urucuia")
    lista += bloco("Oficina no Centro Cultural UFMG", "outra")
    cliente = ClienteFalso(lista, pagina(PARAGRAFOS))
    raws = cc.ConectorCentrosCulturais("centros_culturais", cliente).fetch(None)
    assert len(cliente.pedidos) == 2  # a lista e a página da programação
    assert raws[0].url.endswith("/urucuia#2026-12-12-sábado-cultural")
    assert len({r.url for r in raws}) == 6

    linhas = [{"url": r.url, "payload": r.payload, "sumiu": False} for r in raws]
    prontos = cultura.preparar_centros(linhas, date(2026, 12, 12))
    assert [e["titulo"] for e in prontos] == [
        "A Rua como Palco", "Sábado Cultural", "Laboratório de Dança", "Laboratório de Dança",
    ]  # fmt: skip
    e = prontos[1]
    assert (e["casa"], e["regioes"], e["bairro"]) == (
        "Centro Cultural Urucuia", ["barreiro"], "Pongelupe",
    )  # fmt: skip
    assert e["gratis"] and e["categoria"] == "festas"


def test_mesma_oficina_em_dois_centros():
    def linha(centro):
        payload = {**ler(LISTA)[0], "local": centro, "gratis": True, "tipo": ""}
        return {"url": f"https://x/{centro}#a", "payload": payload, "sumiu": False}

    linhas = [linha("Centro Cultural Venda Nova"), linha("Centro Cultural Urucuia")]
    assert len(cultura.preparar_centros(linhas, date(2026, 12, 1))) == 2


def test_sem_programacao_no_ar_nao_e_erro(relogio):
    cliente = ClienteFalso(bloco("Show no Centro Cultural UFMG", "x"), "")
    assert cc.ConectorCentrosCulturais("centros_culturais", cliente).fetch(None) == []


def test_programacao_ilegivel_e_erro(relogio):
    lista = bloco("Programação de Dezembro - Centro Cultural Urucuia", "urucuia")
    cliente = ClienteFalso(lista, pagina("<p>Em breve</p>"))
    with pytest.raises(AgendaMudou):
        cc.ConectorCentrosCulturais("centros_culturais", cliente).fetch(None)


def test_nomes_dos_centros_tem_regiao():
    for nome in ("Vila Fátima", "Lindéia Regina", "Liberalino Alves de Oliveira", "Zilah Spósito"):
        local = cc.nome_do_centro(f"Programação de Dezembro - Centro Cultural {nome}")
        assert regioes.territorios({"local": local}), nome
