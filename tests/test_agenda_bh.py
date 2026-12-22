from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from selectolax.lexbor import LexborHTMLParser

from connectors.agenda_bh import (
    BRASILIA,
    AgendaMudou,
    ConectorAgendaBH,
    _varios_lugares,
    ler_descricao,
    ler_pagina,
    lugar_do_dia,
    ultima_pagina,
)

FIXTURES = Path(__file__).parent / "fixtures"
PAGINA = (FIXTURES / "agenda_bh.html").read_text(encoding="utf-8")
FESTIVAL = (FIXTURES / "agenda_bh_festival.html").read_text(encoding="utf-8")
ENSAIOS = (FIXTURES / "agenda_bh_ensaios.html").read_text(encoding="utf-8")
HOJE = date(2026, 12, 10)


class ClienteFalso:
    def __init__(self, responder):
        self.responder = responder
        self.consultas = []

    def obter(self, url):
        consulta = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        self.consultas.append(consulta)
        return self.responder(consulta).encode()


def ler(html=PAGINA):
    return [e for _, e in ler_pagina(LexborHTMLParser(html), HOJE)]


def test_evento_com_dia_marcado():
    assert ler()[1] == {
        "titulo": "Espetáculo: O Quebra-Nozes",
        "descricao": "Um dos maiores clássicos da história da dança mundial, O Quebra-Nozes, ganha "
        "versão inédita e chega…",
        "inicio": "2026-12-11",
        "fim": "2026-12-11",
        "hora": "19:00",
        "local": "Minascentro - Avenida Augusto de Lima, 785 - Centro",
        "formato": "apresentacao-artistica",
        "tipo": "danca",
    }


def test_evento_em_andamento_nao_tem_comeco():
    ensaio = ler()[0]
    assert (ensaio["inicio"], ensaio["fim"]) == (None, "2026-12-30")


def test_hoje_e_amanha_sozinhos_viram_data():
    for texto, dia in (("Hoje", "2026-12-10"), ("Amanhã", "2026-12-11")):
        evento = ler(PAGINA.replace("11/12/2026 até 11/12/2026", texto))[1]
        assert (evento["inicio"], evento["fim"]) == (dia, dia)


def test_hora_desconhecida():
    assert ler(PAGINA.replace("19:00 às 21:00", "00:00 às 23:59"))[1]["hora"] is None


def test_pagina_ilegivel_avisa():
    with pytest.raises(AgendaMudou):
        ler(PAGINA.replace("até", "to"))


def test_ultima_pagina():
    assert ultima_pagina(LexborHTMLParser(PAGINA)) == 1
    assert ultima_pagina(LexborHTMLParser("<p>nada</p>")) == 0


def test_fetch_le_todas_as_paginas_e_marca_os_gratuitos():
    so_o_primeiro = PAGINA[: PAGINA.index("O Quebra-Nozes") - 400].split(
        '<div class="listing-block'
    )
    gratis = so_o_primeiro[0] + '<div class="listing-block' + so_o_primeiro[1]
    cliente = ClienteFalso(
        lambda c: gratis if "field_entrada_social_value[Gratuito]" in c else PAGINA
    )
    conector = ConectorAgendaBH("agenda_bh", cliente)
    raws = conector.fetch(datetime.now(BRASILIA))

    assert len(raws) == 3
    assert [r.payload["gratis"] for r in raws] == [True, False, False]
    # As duas páginas da busca, a dos gratuitos e as das duas temporadas.
    assert [c.get("page") for c in cliente.consultas] == ["0", "1", "0", None, None]
    hoje = datetime.now(BRASILIA).date()
    assert cliente.consultas[0]["field_data_end_value"] == hoje.isoformat()
    assert cliente.consultas[0]["field_data_value"] == (hoje + timedelta(days=90)).isoformat()

    [item] = conector.parse(raws[1])
    assert (item.tipo, item.publicado_em) == ("evento", None)
    assert item.url.startswith("https://portalbelohorizonte.com.br/eventos/")


def test_agenda_vazia_avisa():
    with pytest.raises(AgendaMudou):
        ConectorAgendaBH("agenda_bh", ClienteFalso(lambda c: "<p>oi</p>")).fetch(None)


def test_dias_da_temporada_vem_da_pagina_dela():
    horarios = """<section class="business-hours"><div class="field--name-field-data-adicional">
        De quinta a segunda, às 20h.</div></section>"""
    cliente = ClienteFalso(lambda c: PAGINA if c else horarios)
    raws = ConectorAgendaBH("agenda_bh", cliente).fetch(None)
    assert [r.payload.get("dias") for r in raws] == [[0, 1, 4, 5, 6], None, [0, 1, 4, 5, 6]]


def test_pagina_da_temporada_fora_do_ar_nao_derruba_a_agenda():
    def responder(consulta):
        if not consulta:
            raise httpx.ConnectError("fora do ar")
        return PAGINA

    raws = ConectorAgendaBH("agenda_bh", ClienteFalso(responder)).fetch(None)
    assert len(raws) == 3
    assert "dias" not in raws[0].payload


@pytest.mark.parametrize(
    ("pagina", "dia", "lugar"),
    [
        # Em prosa: "No dia 19 de dezembro, às 17h, a programação chega ao Museu Mineiro."
        (FESTIVAL, date(2026, 12, 18), "Sesc Mercado das Flores"),
        (FESTIVAL, date(2026, 12, 19), "Museu Mineiro"),
        (FESTIVAL, date(2026, 12, 21), "Teatro da Biblioteca"),
        (FESTIVAL, date(2026, 12, 23), "Rodoviária de Belo Horizonte"),
        (FESTIVAL, date(2026, 12, 24), None),
        # Em lista: "21/12 (segunda-feira), das 19h às 21h – Ensaio no Mercado da Lagoinha (…)"
        (ENSAIOS, date(2026, 11, 30), "Sede Orisamba/MLab"),
        (ENSAIOS, date(2026, 12, 21), "Mercado da Lagoinha"),
        (ENSAIOS, date(2027, 1, 25), "Mercado da Lagoinha"),
    ],
)
def test_lugar_de_cada_dia_pela_descricao(pagina, dia, lugar):
    assert lugar_do_dia(ler_descricao(LexborHTMLParser(pagina)), dia) == lugar


def test_lugar_vem_antes_do_que_se_ensaia():
    linha = "21/12 (segunda-feira), das 19h às 22h – Ensaio da Bateria no Mercado Distrital do "
    linha += "Cruzeiro (Rua Opala, S/N, Cruzeiro)."
    assert lugar_do_dia(linha, date(2026, 12, 21)) == "Mercado Distrital do Cruzeiro"


def test_dois_lugares_e_nao_lugar_com_endereco():
    assert _varios_lugares("Sede Orisamba/MLab - Rua Fagundes Varela, 91\nMercado da Lagoinha")
    assert not _varios_lugares(
        "Centro Cultural Banco do Brasil - Teatro II\nPraça da Liberdade, 450"
    )
    assert not _varios_lugares("Minascentro - Avenida Augusto de Lima, 785 - Centro")


def test_festival_ganha_o_lugar_do_dia_e_o_gratis_da_pagina():
    hoje = datetime.now(BRASILIA).date()
    perto = hoje + timedelta(days=3)
    # O Quebra-Nozes vira um festival daqui a 3 dias, em dia que a descrição cita.
    descricao = FESTIVAL.replace("21 de dezembro", f"{perto.day} de {MESES[perto.month - 1]}")
    lista = PAGINA.replace("11/12/2026 até 11/12/2026", f"{perto:%d/%m/%Y} até {perto:%d/%m/%Y}")
    lista = lista.replace("/eventos/apresentacao-artistica/danca/", "/eventos/festival/danca/")
    # A busca dos gratuitos volta vazia: o grátis vem da página do evento.
    gratuitos = "field_entrada_social_value[Gratuito]"
    cliente = ClienteFalso(lambda c: ("" if gratuitos in c else lista) if c else descricao)
    raws = ConectorAgendaBH("agenda_bh", cliente).fetch(None)

    festival = next(r.payload for r in raws if "Quebra-Nozes" in r.payload["titulo"])
    assert festival["local"] == "Teatro da Biblioteca"
    assert festival["gratis"] is True


MESES = (
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
)  # fmt: skip
