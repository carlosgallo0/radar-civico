import io
import json
import zipfile

import openpyxl
import pytest

from pipeline import sinisa


def pacote(arquivo: str, codigos: list[str], bh: list, outras: list, capitais: int = 27) -> bytes:
    """Uma planilha no formato do Sinisa: título, cabeçalho em várias linhas e os municípios."""
    livro = openpyxl.Workbook()
    aba = livro.active
    aba.append(["MINISTÉRIO DAS CIDADES"])
    aba.append(["Codigo do IBGE", "Macrorregião", "Município", "UF", "Capital"])
    aba.append(["cod_IBGE", None, None, None, None, *codigos])
    aba.append([3118601, "Sudeste", "Contagem", "MG", None, *outras])
    aba.append([3106200, "Sudeste", "Belo Horizonte", "MG", "Sim", *bh])
    for n in range(capitais - 1):
        aba.append([1000000 + n, "Norte", f"Capital {n:02}", "XX", "sim", *outras])
    planilha = io.BytesIO()
    livro.save(planilha)
    saida = io.BytesIO()
    with zipfile.ZipFile(saida, "w") as z:
        z.writestr(
            f"Água - Base Municipal/SINISA_{arquivo}_Base Municipal_2025.xlsx", planilha.getvalue()
        )
        z.writestr(f"Água - Locais + Regionais/SINISA_{arquivo}_Locais.xlsx", b"outra")
    return saida.getvalue()


def test_capitais_acha_as_colunas_pelo_codigo():
    lido = sinisa.capitais(
        pacote("AGUA_Indicadores", ["IAG0004"], [96.36], [50]), "AGUA_Indicadores"
    )
    assert len(lido) == 27 and 3118601 not in lido
    assert lido[3106200]["IAG0004"] == 96.36
    assert lido[3106200]["Município"] == "Belo Horizonte"


def test_capital_a_menos_e_erro():
    with pytest.raises(sinisa.PlanilhaMudou, match="26 capitais"):
        sinisa.capitais(pacote("X", ["IAG0004"], [1], [1], capitais=26), "X")


def test_valor_separa_o_que_passou_de_100_do_que_falta():
    cheio = {"IES0007": None, "GTE0009": 769642, "GTE0019": 0}
    assert sinisa.valor(cheio, "esgoto") == "acima"
    # Em 2024, o vazio vinha escrito.
    texto = "Não calculado (campos obrigatórios vazios: [gte0018])"
    assert sinisa.valor({"IES0007": texto, "GTE0009": 1, "GTE0019": None}, "esgoto") is None
    assert sinisa.valor({"IES0007": 91.76}, "esgoto") == 91.76
    # A perda não tem teto de 100%: em branco é só falta de número.
    assert sinisa.valor({"IAG2013": None}, "perdas") is None
    with pytest.raises(sinisa.PlanilhaMudou):
        sinisa.valor({}, "agua")


def test_perda_sem_a_agua_importada_e_a_conta_da_copasa():
    # BH em 2024, da planilha oficial, em mil m³. A Copasa fala em 38%.
    bh = dict(zip(sinisa.VOLUMES, (265464.13, 253164.5, 376.08, 13103.09, 150993.09), strict=True))
    assert sinisa.perda_sem_importada(bh) == 38.04


def test_o_caminho_da_agua_fecha_a_conta():
    # BH em 2025, da planilha oficial.
    agua = zip(sinisa.VOLUMES, (268340.72, 503808.47, 2125.18, 12804.24, 153629.13), strict=True)
    c = sinisa.caminho({**dict(agua), "GTE1002": 125074.24, "GTE1014": 117970.03})
    assert c["entra"] == 8509 and c["perdida"] == 3164
    assert abs(c["entra"] - c["perdida"] - c["outros"] - c["usada"]) <= 2  # arredondamento
    assert c["usada"] > c["coletado"] > c["tratado"]


def test_o_json_do_site_esta_inteiro():
    dados = json.loads(sinisa.SAIDA.read_text("utf-8"))
    assert dados["ano"] == max(sinisa.PLANILHAS) and len(dados["capitais"]) == 27
    bh = next(c for c in dados["capitais"] if c["nome"] == "Belo Horizonte")
    assert {i: bh[i] for i in sinisa.INDICADORES} == {
        i: dados["bh"][-1][i] for i in sinisa.INDICADORES
    }
    assert dados["caminho"]["entra"] > dados["caminho"]["usada"] > dados["caminho"]["tratado"]
    for c in dados["capitais"]:
        for i in sinisa.INDICADORES:
            assert c[i] in (None, "acima") or 0 <= c[i] <= 100
