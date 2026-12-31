import io
import json
from datetime import datetime

import openpyxl
import pytest

from pipeline import qualidade_agua as qa

CABECALHO = (
    "Classe de Enquadramento", "Estação", "Data de Amostragem",
    "Sinal Demanda Bioquímica de Oxigênio", "Demanda Bioquímica de Oxigênio",
)  # fmt: skip


def test_coletas_dos_nossos_pontos():
    linhas = [
        ("RELATÓRIO: [Resultados]", None, None, None, None),
        CABECALHO,
        ("Classe 3", "BV155", datetime(2025, 1, 13), None, 90.1),
        ("Classe 3", "BV155", 45760.0, None, "8,1"),
        ("Classe 2", "BV067", datetime(2025, 1, 13), "<", 2),
        ("Classe 3", "BV154", datetime(2025, 1, 13), None, None),
        ("Classe 2", "AV007", datetime(2025, 1, 13), None, 4),
    ]
    assert qa.coletas(linhas) == {
        "BV155": {"2025-01-13": 90.1, "2025-04-13": 8.1},
        "BV067": {"2025-01-13": 2.0},
    }


def test_planilha_sem_a_dbo():
    with pytest.raises(qa.PlanilhaMudou):
        qa.coletas([("Estação", "Data de Amostragem", "pH")])


def test_folhas_de_um_xlsx():
    livro = openpyxl.Workbook()
    livro.active.append(CABECALHO)
    livro.active.append(("Classe 3", "BV154", datetime(2024, 10, 7), None, 37.6))
    livro.create_sheet("vazia")
    saida = io.BytesIO()
    livro.save(saida)
    primeira, vazia = (qa.coletas(linhas) for linhas in qa.folhas(saida.getvalue()))
    assert primeira == {"BV154": {"2024-10-07": 37.6}}
    assert vazia == {}


def test_endereco_da_planilha():
    link = '<a href="/bitstream/123456789/3077/1/2017.xlsx">'
    esperado = (
        "http://www.repositorioigam.meioambiente.mg.gov.br/bitstream/123456789/3077/1/2017.xlsx"
    )
    # A página repete o link: no nome do arquivo e em "Visualizar/Abrir".
    assert qa.endereco(link * 2, 3077) == esperado
    with pytest.raises(qa.PlanilhaMudou):
        qa.endereco("<p>sem arquivo</p>", 3077)


def test_baixar_continua_de_onde_parou(tmp_path):
    class Cliente:
        pedidos = 0

        def obter(self, url, maximo=0):
            self.pedidos += 1
            return b"planilha" if maximo else b'<a href="/bitstream/1/2/1/a.xls">'

    cliente = Cliente()
    assert qa.baixar(cliente, 411, tmp_path / "igam") == b"planilha"
    assert qa.baixar(cliente, 411, tmp_path / "igam") == b"planilha"
    assert cliente.pedidos == 2  # a página e a planilha, uma vez só


def test_montar_junta_e_ordena():
    dados = qa.montar(
        [
            {"BV155": {"2025-01-13": 90.1}, "BV154": {"2025-01-13": 16.0}},
            {"BV155": {"1997-07-01": 46.0}, "BV067": {"1997-07-01": 0.3}},
        ],
        "2026-12-30",
    )
    assert dados["pontos"]["arrudas"]["coletas"] == [["1997-07-01", 46.0], ["2025-01-13", 90.1]]
    assert dados["pontos"]["arrudas"]["limite"] == 10
    with pytest.raises(qa.PlanilhaMudou, match="BV067"):
        qa.montar([{"BV155": {"2025-01-13": 1}, "BV154": {"2025-01-13": 1}}], "2026-12-30")


def test_o_arquivo_do_site_tem_a_serie_inteira():
    dados = json.loads(qa.SAIDA.read_text(encoding="utf-8"))
    for ponto in dados["pontos"].values():
        anos = {d[:4] for d, _ in ponto["coletas"]}
        assert anos == {str(a) for a in range(1997, int(max(anos)) + 1)}
