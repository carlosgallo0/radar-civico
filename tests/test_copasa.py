from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from connectors import copasa
from pipeline import painel

PAGINA = (Path(__file__).parent / "fixtures" / "copasa" / "reservatorios.html").read_text(
    encoding="utf-8"
)
HOJE = date(2026, 12, 21)


class Cliente:
    def obter(self, url):
        assert url == copasa.PAGINA
        return PAGINA.encode()


def test_tres_dias_do_mais_velho_ao_mais_novo():
    dias = copasa.ler_tabela(PAGINA, HOJE)
    assert [d["dia"] for d in dias] == ["2026-12-19", "2026-12-20", "2026-12-21"]
    assert dias[-1]["niveis"] == {
        "Sistema Paraopeba": 81.7,
        "Rio Manso": 100.0,
        "Serra Azul": 42.7,
        "Vargem das Flores": 100.0,
    }


def test_dia_sem_ano_vira_o_ano_certo():
    assert copasa.quando("21/Dezembro", HOJE) == HOJE
    assert copasa.quando("31/Dezembro", date(2027, 1, 1)) == date(2026, 12, 31)
    with pytest.raises(copasa.TabelaMudou):
        copasa.quando("Ontem", HOJE)


def test_dia_sem_o_nivel_do_sistema_fica_de_fora():
    sem_o_ultimo = PAGINA.replace(
        "&nbsp;81,7&nbsp;%</span></span></span></p>\n\t\t\t</td>\n\t\t</tr>",
        "-</span></span></span></p>\n\t\t\t</td>\n\t\t</tr>",
    )
    assert sem_o_ultimo != PAGINA
    dias = copasa.ler_tabela(sem_o_ultimo, HOJE)
    assert [d["dia"] for d in dias] == ["2026-12-19", "2026-12-20"]


@pytest.mark.parametrize(
    "html", ["<html><body>Manutenção</body></html>", PAGINA.replace("81,7", "")]
)
def test_pagina_sem_a_tabela_avisa(html):
    with pytest.raises(copasa.TabelaMudou):
        copasa.ler_tabela(html, HOJE)


def test_conector_e_resumo():
    conector = copasa.ConectorCopasa("copasa", Cliente())
    [raw] = conector.fetch(datetime.now(UTC))
    assert raw.payload["indicador"] == "reservatorios"
    assert len(raw.payload["dias"]) == 3
    [item] = conector.parse(raw)
    assert item.titulo == "Nível dos reservatórios do Sistema Paraopeba"
    resumo = painel.preparar([{"url": raw.url, "payload": raw.payload}])["reservatorios"]
    assert resumo["sistema"] == 81.7
    assert resumo["reservatorios"] == {
        "Rio Manso": 100.0,
        "Serra Azul": 42.7,
        "Vargem das Flores": 100.0,
    }
    assert resumo["url"] == copasa.PAGINA
