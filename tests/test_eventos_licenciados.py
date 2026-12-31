import json
from datetime import date, datetime
from pathlib import Path

import pytest

from connectors import eventos_licenciados as lic
from pipeline import cultura, regioes

BRUTO = (Path(__file__).parent / "fixtures" / "eventos_licenciados.json").read_bytes()
LICENCAS = {f["properties"]["NOME_EVENTO"].strip(): f for f in json.loads(BRUTO)["features"]}
HOJE = date(2026, 12, 30)
RUA, PARTICULAR = "Logradouros públicos", "Imóveis privados"


class ClienteFalso:
    def __init__(self, corpo=BRUTO):
        self.corpo = corpo
        self.pedidos = []

    def obter(self, url):
        self.pedidos.append(url)
        return self.corpo


@pytest.fixture(autouse=True)
def hoje(monkeypatch):
    class Relogio(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 30, 12, tzinfo=tz)

    monkeypatch.setattr(lic, "datetime", Relogio)


def test_so_o_autorizado_e_aberto():
    cliente = ClienteFalso()
    raws = lic.ConectorEventosLicenciados("eventos_licenciados", cliente).fetch(None)
    assert [r.payload["titulo"] for r in raws] == [
        "Virada da Pampulha (Bandeirantes)",
        "Illusions Circus (Venda Nova)",
        "Circuito Natal da Mineiridade",
    ]
    assert "Evento%20autorizado" in cliente.pedidos[0]
    assert len({r.url for r in raws}) == 3


def test_os_campos_da_agenda():
    e = lic.ler_licenca(LICENCAS["Circuito Natal da Mineiridade"], HOJE)
    assert e.pop("url").startswith("https://bhmap.pbh.gov.br/v2/mapa/idebhgeo#zoom=7&lat=7790764")
    assert e == {
        "titulo": "Circuito Natal da Mineiridade",
        "descricao": lic.DESCRICAO,
        "inicio": "2026-12-11",
        "fim": "2027-01-03",
        "hora": "12:00",
        "local": "Praça Domingos Gatti, 17 - Barreiro",
        "bairro": "Barreiro",
        "ponto": [603125, 7790764],
        "formato": "evento-de-rua",
        "tipo": "lazer",
        "gratis": False,
    }
    assert regioes.territorios(e)[0].regiao == "barreiro"


def test_o_que_passou_fica_de_fora():
    assert lic.ler_licenca(LICENCAS["Virada da Pampulha"], date(2027, 1, 1)) is None


def test_festa_que_vira_a_noite_e_de_um_dia_so():
    licenca = json.loads(json.dumps(LICENCAS["Virada da Pampulha"]))
    licenca["properties"]["DATA_HORA_FIM"] = "01/01/2027 03:00:00"
    assert lic.ler_licenca(licenca, HOJE)["fim"] == "2026-12-31"


def test_sem_nenhuma_licenca_nao_e_erro():
    cliente = ClienteFalso(b'{"features": []}')
    assert lic.ConectorEventosLicenciados("eventos_licenciados", cliente).fetch(None) == []


def test_camada_que_mudou_de_campos_e_erro():
    cliente = ClienteFalso(b'{"features": [{"properties": {"NOME": "x"}, "geometry": null}]}')
    with pytest.raises(KeyError):
        lic.ConectorEventosLicenciados("eventos_licenciados", cliente).fetch(None)


@pytest.mark.parametrize(
    ("nome", "local", "esperado"),
    [
        ("SAMBA DE BOA NA PRAÇA!", RUA, "show"),
        ("RUA DE LAZER  LINDÉIA", RUA, "evento-de-rua"),
        ("Ensaio Bloco Fita Amarela", RUA, "evento-de-rua"),
        ("Feira Literária Página Preta", RUA, "feira"),
        ("World Circus", PARTICULAR, "circo"),
        # Particular: só o que é aberto por natureza.
        ("PAGODE DO CONDE", PARTICULAR, None),
        ("Aniversário Deu Samba", RUA, None),
        ("Confraternização de Natal", RUA, None),
        ("Corrida Snoopy", RUA, None),
        ("CIRCUITO DE CORRIDAS CORRE NA VILA", RUA, None),
        ("Câmara Itinerante ¿ Cantata de Natal com a Vereadora", RUA, None),
        ("Festa das Crianças Fulana", RUA, None),
        ("Festival de Louvor", RUA, None),
        ("Evento Cultural", RUA, None),
        ("Natal 2026", RUA, None),
        ("Reunião", RUA, None),
    ],
)
def test_classificar(nome, local, esperado):
    assert (lic.classificar(nome, local) or [None])[0] == esperado


@pytest.mark.parametrize(
    ("nome", "bairro", "esperado"),
    [
        ("RUA DE LAZER  HORTO", "Horto", "Rua de Lazer Horto"),
        ("rua de lazer", "Floresta", "Rua de lazer (Floresta)"),
        ("Sabado do Padre Eustaquio ", "Padre Eustáquio", "Sábado do Padre Eustáquio"),
        ("DUELO DE MCS NACIONAL - BH", "Centro", "Duelo de MCs Nacional - BH"),
        ('LANÇAMENTO DO "ARREDA O BLOCO"', "Tupi", 'Lançamento do "Arreda o Bloco"'),
    ],
)  # fmt: skip
def test_titulo(nome, bairro, esperado):
    assert lic.titulo(nome, bairro) == esperado


def _evento(titulo, inicio, fim, *regioes_):
    return {
        "titulo": titulo,
        "inicio": inicio,
        "fim": fim,
        "hora": None,
        "casa": None,
        "regioes": [*regioes_],
    }


def test_a_agenda_vale_mais_que_a_licenca():
    agenda = [
        _evento("Natal da Mineiridade 2026", None, "2027-01-06", "centro-sul"),
        _evento("Ensaio Bloco Besourinhos", "2027-01-09", "2027-01-09"),
    ]
    repetidos = [
        _evento("Natal da Mineiridade 2026", "2026-12-03", "2027-01-06", "centro-sul"),
        _evento("Ensaio Aberto Bloco Besourinhos", "2027-01-09", "2027-01-09", "leste"),
    ]
    novos = [
        _evento("Circuito Natal da Mineiridade", "2026-12-11", "2027-01-03", "barreiro"),
        _evento("Ensaio Bloco Besourinhos", "2027-01-16", "2027-01-16", "leste"),
    ]
    juntos = cultura.juntar_por_nome(agenda, repetidos + novos)
    assert sorted(map(id, juntos)) == sorted(map(id, agenda + novos))
