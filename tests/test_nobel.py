import json
from datetime import UTC, datetime

import pytest

from connectors.nobel import ConectorNobel, NobelMudou, ler_premios

DADOS = {
    "nobelPrizes": [
        {
            "awardYear": "2026",
            "category": {"en": "Literature"},
            "laureates": [{"knownName": {"en": "Anne Carson"}}],
        },
        {
            "awardYear": "2026",
            "category": {"en": "Peace"},
            "laureates": [{"orgName": {"en": "Uma Organização"}}],
        },
        {"awardYear": "2026", "category": {"en": "Physics"}},  # não houve
    ]
}


class ClienteFalso:
    def __init__(self, *respostas):
        self.respostas = list(respostas)

    def obter(self, url):
        return json.dumps(self.respostas.pop(0)).encode()


def test_ler_premios():
    literatura, paz = ler_premios(DADOS)
    assert literatura[0] == "https://www.nobelprize.org/prizes/literature/2026/summary/"
    assert literatura[1] == {"ano": 2026, "categoria": "Literatura", "premiados": ["Anne Carson"]}
    assert paz[1]["premiados"] == ["Uma Organização"]


def test_antes_de_outubro_vale_o_ano_anterior():
    c = ConectorNobel("nobel", ClienteFalso({"nobelPrizes": []}, DADOS))
    raws = c.fetch(datetime.now(UTC))
    assert c.parse(raws[0])[0].titulo == "Nobel de Literatura 2026: Anne Carson"


def test_sem_premiados_avisa():
    vazio = {"nobelPrizes": []}
    with pytest.raises(NobelMudou):
        ConectorNobel("nobel", ClienteFalso(vazio, vazio)).fetch(datetime.now(UTC))
