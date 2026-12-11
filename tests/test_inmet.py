import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from connectors.inmet import BELO_HORIZONTE, ConectorInmet, PrevisaoMudou, ler_previsao, tempo

FIXTURE = Path(__file__).parent / "fixtures" / "inmet_previsao.json"
RESPOSTA = json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_le_os_cinco_dias():
    dias = ler_previsao(RESPOSTA)
    assert [d["dia"] for d in dias] == [f"2026-12-{n}" for n in range(10, 15)]
    assert dias[4] == {
        "dia": "2026-12-14", "maxima": 30, "minima": 21, "tempo": "chuva",
        "resumo": "Muitas nuvens com pancadas de chuva isoladas",
    }  # fmt: skip


def test_dia_por_turno_fica_com_o_mais_grave():
    assert ler_previsao(RESPOSTA)[0]["tempo"] == "trovoada"  # de manhã era só chuva


def test_so_um_turno():
    noite = RESPOSTA[BELO_HORIZONTE]["10/12/2026"]["noite"]
    [dia] = ler_previsao({BELO_HORIZONTE: {"10/12/2026": {"noite": noite}}})
    assert (dia["maxima"], dia["minima"]) == (32, 18)


@pytest.mark.parametrize(
    ("resumo", "esperado"),
    [
        ("Céu claro", "sol"),
        ("Poucas nuvens", "parcial"),
        ("Muitas nuvens", "nublado"),
        ("Muitas nuvens com possibilidade de chuva isolada", "chuva"),
        ("Nublado com pancadas de chuva e trovoadas isoladas", "trovoada"),
    ],
)
def test_desenho(resumo, esperado):
    assert tempo(resumo) == esperado


@pytest.mark.parametrize(
    "resposta",
    [{}, {BELO_HORIZONTE: {}}, {BELO_HORIZONTE: {"10/12/2026": {"resumo": "Céu claro"}}}],
)
def test_formato_novo_avisa(resposta):
    with pytest.raises(PrevisaoMudou):
        ler_previsao(resposta)


def test_fetch_e_parse():
    class Cliente:
        def obter(self, url):
            return FIXTURE.read_bytes()

    conector = ConectorInmet("inmet", Cliente())
    [raw] = conector.fetch(datetime.now(UTC))
    assert len(raw.payload["dias"]) == 5
    [item] = conector.parse(raw)
    assert (item.tipo, item.source_id) == ("indicador", "inmet")
