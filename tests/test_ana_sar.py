import json
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from connectors import ana_sar
from pipeline import painel

PASTA = Path(__file__).parent / "fixtures" / "ana_sar"


def dados(codigo=50001):
    return json.loads((PASTA / f"{codigo}.json").read_text(encoding="utf-8"))


class Cliente:
    def obter(self, url):
        return (PASTA / f"{url.split('=')[-1]}.json").read_bytes()


def test_dia_sem_medicao_fica_de_fora():
    volumes = ana_sar.ler_serie(dados())["volumes"]
    # Em 30/12/2026, os dias 29 e 30 ainda vinham como "NaN".
    assert max(volumes) == "2026-12-28"
    assert volumes["2026-12-28"] == 150.83
    # O primeiro ano só traz os últimos dias.
    assert min(volumes) == "2022-12-30"


def test_o_nivel_do_sistema_e_o_que_a_copasa_publica():
    [raw] = ana_sar.ConectorAnaSar("ana_sar", Cliente()).fetch(datetime.now(UTC))
    assert raw.payload["dia"] == "2026-12-28"
    # A Copasa também deu 81,3% nesse dia, com o Rio Manso em 100% (ele passou da capacidade).
    assert raw.payload["niveis"] == {
        "Sistema Paraopeba": 81.3,
        "Rio Manso": 100.0,
        "Vargem das Flores": 96.5,
        "Serra Azul": 42.8,
    }


def test_resumo_do_painel_com_o_ano_anterior():
    conector = ana_sar.ConectorAnaSar("ana_sar", Cliente())
    [raw] = conector.fetch(datetime.now(UTC))
    [item] = conector.parse(raw)
    assert item.titulo == "Nível dos reservatórios do Sistema Paraopeba"
    resumo = painel.preparar([{"url": raw.url, "payload": raw.payload}])["reservatorios"]
    assert resumo["sistema"] == 81.3
    assert "Sistema Paraopeba" not in resumo["reservatorios"]
    assert resumo["ha_um_ano"]["dia"] == "2025-12-28"
    assert resumo["ha_um_ano"]["reservatorios"].keys() == resumo["reservatorios"].keys()
    assert resumo["url"] == ana_sar.PAGINA


def test_vale_o_ultimo_dia_com_os_tres():
    um = {"capacidade": 100, "volumes": {"2026-12-27": 50, "2026-12-28": 40}}
    outro = {"capacidade": 100, "volumes": {"2026-12-27": 150}}
    assert ana_sar.resumir({"A": um, "B": outro}) == {
        "dia": "2026-12-27",
        "niveis": {"Sistema Paraopeba": 75.0, "A": 50.0, "B": 100.0},
    }
    with pytest.raises(ana_sar.SerieMudou):
        ana_sar.resumir({"A": um, "B": {"capacidade": 100, "volumes": {"2026-12-01": 1}}})


def test_ano_bissexto():
    assert ana_sar.um_ano_antes(date(2028, 2, 29)) == date(2027, 2, 28)
    assert ana_sar.um_ano_antes(date(2026, 12, 31)) == date(2025, 12, 31)


@pytest.mark.parametrize("mudanca", [{"capacidade": None}, {"listaAno": []}])
def test_serie_mudou(mudanca):
    with pytest.raises(ana_sar.SerieMudou):
        ana_sar.ler_serie({**dados(), **mudanca})


def test_codigo_trocado():
    class Trocado:
        def obter(self, url):
            return (PASTA / "50003.json").read_bytes()

    with pytest.raises(ana_sar.SerieMudou, match="Rio Manso"):
        ana_sar.ConectorAnaSar("ana_sar", Trocado()).fetch(datetime.now(UTC))
