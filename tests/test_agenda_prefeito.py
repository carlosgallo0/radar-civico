from datetime import UTC, date, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from connectors import agenda_prefeito as conector
from connectors.agenda_prefeito import AgendaSemChave, ConectorAgendaPrefeito
from pipeline import agenda_prefeito, exportar, fontes

FIXTURE = Path(__file__).parent / "fixtures" / "agenda_prefeito.json"
HOJE = date(2026, 12, 14)


class Cliente:
    def __init__(self):
        self.pedidos = []

    def obter(self, url, cabecalhos=None):
        self.pedidos.append((url, cabecalhos))
        return FIXTURE.read_bytes()


def coletar(cliente=None):
    conn = ConectorAgendaPrefeito("pbh_agenda_prefeito", cliente or Cliente(), chave="segredo")
    return conn, conn.fetch(datetime(2026, 1, 1, tzinfo=UTC))


def test_le_titulo_local_e_horario():
    _, (raw,) = coletar()
    primeiros = raw.payload["compromissos"][:2]
    assert primeiros == [
        {
            "titulo": "Despachos internos",
            "local": None,
            "dia_todo": False,
            "inicio": "2026-12-14T08:30:00-03:00",
            "fim": "2026-12-14T10:00:00-03:00",
        },
        {
            "titulo": "Entrega da revitalização da Praça da Estação",
            "local": "Praça Rui Barbosa, Centro, Belo Horizonte - MG",
            "dia_todo": False,
            "inicio": "2026-12-14T10:30:00-03:00",
            "fim": "2026-12-14T11:30:00-03:00",
        },
    ]
    assert raw.url == conector.PAGINA


def test_pula_cancelado_e_sem_titulo():
    _, (raw,) = coletar()
    titulos = [c["titulo"] for c in raw.payload["compromissos"]]
    assert "Reunião com o secretariado" not in titulos
    assert len(titulos) == 5


def test_chave_vai_no_cabecalho_e_descricao_nao_e_pedida():
    cliente = Cliente()
    coletar(cliente)
    ((url, cabecalhos),) = cliente.pedidos
    assert cabecalhos == {"X-Goog-Api-Key": "segredo"}
    assert "segredo" not in url
    consulta = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
    assert "description" not in consulta["fields"]
    assert consulta["singleEvents"] == "true"
    assert url.startswith("https://www.googleapis.com/calendar/v3/calendars/c_3a94")


def test_janela_comeca_hoje_em_brasilia():
    consulta = parse_qs(urlsplit(conector.endereco(HOJE)).query)
    assert consulta["timeMin"] == ["2026-12-14T00:00:00-03:00"]
    assert consulta["timeMax"] == ["2026-12-22T00:00:00-03:00"]


def test_sem_chave_avisa(monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    with pytest.raises(AgendaSemChave):
        ConectorAgendaPrefeito("pbh_agenda_prefeito", Cliente()).fetch(datetime.now(UTC))


def test_parse_e_um_item_so():
    conn, (raw,) = coletar()
    (item,) = conn.parse(raw)
    assert item.titulo == "Agenda do prefeito Álvaro Damião"


def test_registrada_no_catalogo():
    (fonte,) = [f for f in fontes.carregar() if f.id == "pbh_agenda_prefeito"]
    assert isinstance(fontes.criar_conector(fonte, Cliente()), ConectorAgendaPrefeito)


def linhas():
    _, (raw,) = coletar()
    return [{"url": raw.url, "payload": raw.payload}]


def test_organiza_por_dia_com_o_dia_todo_na_frente():
    agenda = agenda_prefeito.preparar(linhas(), HOJE)
    dias = [d["dia"] for d in agenda["dias"]]
    assert dias == ["2026-12-14", "2026-12-15", "2026-12-16", "2026-12-18"]
    dia15 = agenda["dias"][1]["compromissos"]
    assert [(c["hora"], c["titulo"]) for c in dia15] == [
        (None, "Agenda em Brasília"),
        ("14:00", "Reunião com a bancada mineira na Câmara dos Deputados"),
    ]
    assert agenda["dias"][0]["compromissos"][0]["fim"] == "10:00"
    # O dia todo de 15 a 16: o Google diz que acaba no 17.
    assert [c["titulo"] for c in agenda["dias"][2]["compromissos"]] == ["Agenda em Brasília"]


def test_o_que_ja_passou_sai():
    agenda = agenda_prefeito.preparar(linhas(), date(2026, 12, 16))
    assert [d["dia"] for d in agenda["dias"]] == ["2026-12-16", "2026-12-18"]


def test_sem_coleta_nao_ha_agenda():
    assert agenda_prefeito.preparar([], HOJE) is None


def test_exportar_leva_a_agenda():
    agora = datetime(2026, 12, 14, 12, tzinfo=UTC)
    dados = exportar.montar([], [], [], [], {}, [], [], [], agora, prefeito=linhas())
    assert dados["agenda_prefeito"]["dias"][0]["dia"] == "2026-12-14"
    assert exportar.montar([], [], [], [], {}, [], [], [], agora)["agenda_prefeito"] is None
