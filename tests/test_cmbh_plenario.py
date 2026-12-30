from datetime import UTC, date, datetime

import pytest

from connectors import cmbh_plenario
from connectors.cmbh_plenario import (
    ConectorCmbhPlenario,
    autores,
    ler_resultado,
    ler_reunioes,
    link_da_pauta,
    link_do_resultado,
    paragrafos_do_docx,
    situacao,
)
from connectors.leis import RespostaInesperada

REUNIAO_107 = "2c907f76a1e3a5a801a2095d6b7a248c"


@pytest.fixture
def plen(fixture):
    return lambda nome: fixture(f"cmbh_plenario/{nome}")


def texto(plen, nome):
    return plen(nome).decode("utf-8", "replace")


def test_le_as_reunioes_do_plenario(plen):
    reunioes = list(ler_reunioes(texto(plen, "reunioes.html")))
    assert reunioes[0] == (
        date(2026, 12, 17),
        "https://cmbhsilint.cmbh.mg.gov.br/silinternet/servico/reuniao?id=2c907f76a1e3a5a801a2095e646a2496",
    )
    assert len(reunioes) == 7


def test_busca_que_mudou_e_erro():
    with pytest.raises(RespostaInesperada):
        list(ler_reunioes("<html><body>Pesquisa de fonte não autorizada.</body></html>"))


def test_acha_o_documento_do_resultado(plen):
    link = link_do_resultado(texto(plen, "reuniao_107.html"))
    assert link.endswith("idDocReuniao=2c907f76a1e3a5a801a276952d8f1149")


def test_a_pauta_traz_os_mesmos_projetos_do_resultado(plen):
    link = link_da_pauta(texto(plen, "reuniao_107.html"))
    assert link.endswith("idDocReuniao=2c907f76a1e3a5a801a266cdbe0104aa")
    pauta = list(ler_resultado(paragrafos_do_docx(plen("pauta_107.docx"))))
    resultado = list(ler_resultado(paragrafos_do_docx(plen("resultado_107.docx"))))
    assert [(p["numero"], p["ementa"], p["autores"]) for p in pauta] == [
        (p["numero"], p["ementa"], p["autores"]) for p in resultado
    ]
    assert pauta[0]["situacao"] == "Na pauta do plenário em 1º turno"


def test_projetos_aprovados(plen):
    projetos = list(ler_resultado(paragrafos_do_docx(plen("resultado_107.docx"))))
    resumo = [(p["sigla"], p["numero"], p["ano"], p["situacao"]) for p in projetos]
    assert resumo[:3] == [
        ("PL", "967", "2026", "Aprovado em 1º turno"),
        ("PL", "426", "2025", "Aprovado em 2º turno"),  # pelo substitutivo
        ("PL", "785", "2026", "Aprovado em 1º turno"),
    ]
    # Requerimentos ficam de fora.
    assert all(p["sigla"] == "PL" for p in projetos)
    assert len(projetos) == 9


def test_projeto_rejeitado_com_ementa_e_autoria(plen):
    [primeiro, *_] = ler_resultado(paragrafos_do_docx(plen("resultado_106.docx")))
    assert primeiro["numero"] == "1025"
    assert primeiro["situacao"] == "Rejeitado em 1º turno"
    assert primeiro["ementa"].startswith("Institui a Política Municipal de Desenvolvimento")
    assert primeiro["autores"] == [
        {"nome": "Iza Lourença", "partido": None, "parlamentar": True},
        {"nome": "Cida Falabella", "partido": None, "parlamentar": True},
    ]


@pytest.mark.parametrize(
    ("resultado", "turno", "esperado"),
    [
        ("Transferida para a reunião seguinte", "1º turno", "Adiado em 1º turno"),
        ("Retirado de pauta", "1º turno", "Retirado de pauta"),
        (None, "2º turno", "Na pauta do plenário em 2º turno"),
        ("Mantido o veto", None, "Mantido o veto"),
    ],
)
def test_situacao(resultado, turno, esperado):
    assert situacao(resultado, turno) == esperado


def test_autoria_do_executivo():
    assert autores("Executivo. Prefeito Fulano.") == [
        {"nome": "Prefeitura", "partido": None, "parlamentar": False}
    ]


class ClienteFalso:
    def __init__(self, plen):
        self.plen, self.consultas, self.downloads = plen, [], []

    def consultar(self, url, campos):
        self.consultas.append((url, campos))
        if url.endswith("pesquisar.php"):
            assert campos["orgaoPromotor"] == cmbh_plenario.PLENARIO
            return self.plen("reunioes.html")
        if campos["urlReuniao"].endswith(REUNIAO_107):
            return self.plen("reuniao_107.html")
        return b"<ul><li><h4>Pauta da reuni\xc3\xa3o</h4></li></ul>"  # sem resultado ainda

    def obter(self, url):
        self.downloads.append(url)
        return self.plen("resultado_107.docx")


def test_coleta_so_reunioes_passadas_e_com_resultado(plen, monkeypatch):
    monkeypatch.setattr(cmbh_plenario, "hoje_em_bh", lambda: date(2026, 12, 15))
    cliente = ClienteFalso(plen)
    conector = ConectorCmbhPlenario("cmbh_plenario", cliente)
    raws = conector.fetch(datetime(2026, 12, 14, tzinfo=UTC))
    # 17 e 16/12 ainda não aconteceram; 15, 14, 12, 11 e 10/12, sim (no máximo 5).
    assert len(cliente.consultas) == 1 + 5
    assert len(cliente.downloads) == 1  # só a de 14/12 tem resultado no exemplo
    assert len(raws) == 9
    raw = raws[0]
    assert raw.url == (
        "https://www.cmbh.mg.gov.br/atividade-legislativa/pesquisar-reunioes/"
        f"{REUNIAO_107}?proposicao=PL-967-2026"
    )
    assert raw.payload["data"] == "2026-12-14"
    [item] = conector.parse(raw)
    assert item.tipo == "proposicao"
    assert item.titulo.startswith("Projeto de lei 967/2026: Autoriza o Executivo")


SO_A_PAUTA = """<ul>
  <li><h4>Pauta da reunião</h4><p><a href="https://exemplo.leg.br/pauta">x</a>Pauta.docx</p></li>
</ul>"""


@pytest.mark.parametrize(("hoje", "baixa"), [(date(2026, 12, 14), 1), (date(2026, 12, 15), 0)])
def test_no_dia_da_reuniao_vale_a_pauta(plen, monkeypatch, hoje, baixa):
    monkeypatch.setattr(cmbh_plenario, "hoje_em_bh", lambda: hoje)

    class SemResultado(ClienteFalso):
        def consultar(self, url, campos):
            if campos["urlReuniao"].endswith(REUNIAO_107):
                return SO_A_PAUTA.encode()
            return super().consultar(url, campos)

        def obter(self, url):
            self.downloads.append(url)
            return plen("pauta_107.docx")

    cliente = SemResultado(plen)
    raws = ConectorCmbhPlenario("cmbh_plenario", cliente).fetch(datetime(2026, 12, 13, tzinfo=UTC))
    # Passado o dia sem resultado, a pauta não diz o que aconteceu: fica de fora.
    assert cliente.downloads == ["https://exemplo.leg.br/pauta"] * baixa
    assert {r.payload["situacao"] for r in raws} <= {
        "Na pauta do plenário em 1º turno",
        "Na pauta do plenário em 2º turno",
    }
    assert len(raws) == 9 * baixa
