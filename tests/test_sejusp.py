from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import unquote

import pytest

from connectors import sejusp
from pipeline import painel

FIXTURES = Path(__file__).parent / "fixtures" / "sejusp"
PAGINA = (FIXTURES / "pagina.html").read_text(encoding="utf-8")
ARQUIVOS = {
    "Banco Vitimas de Homicidio Consumado": "homicidios.csv",
    "Banco Crimes Violentos 2019 a 2023": "crimes_2019_2023.csv",
    "Banco Crimes Violentos 2024 a 2026": "crimes_2024_2026.csv",
}


class Cliente:
    def __init__(self):
        self.pedidos = []

    def obter(self, url, maximo=None):
        self.pedidos.append(unquote(url))
        if url == sejusp.PAGINA:
            return PAGINA.encode()
        nome = next(arquivo for comeco, arquivo in ARQUIVOS.items() if comeco in unquote(url))
        return (FIXTURES / nome).read_bytes()


def test_acha_os_arquivos_pelo_nome():
    arquivos = sejusp.links_dos_arquivos(PAGINA)
    assert set(arquivos) == {
        "Banco Crimes Violentos 2012 a 2018 - Atualizado Setembro 2026",
        "Banco Crimes Violentos 2019 a 2023 - Atualizado Novembro 2026",
        "Banco Crimes Violentos 2024 a 2026 - Atualizado Novembro 2026",
        "Banco Vitimas de Homicidio Consumado - Atualizado Novembro 2026",
        "Banco Furto Consumado - Atualizado Novembro 2026",
        "Dicionario de Dados Bases Completas - Dados Abertos",
    }
    # O link relativo vira endereço completo.
    assert all(url.startswith("https://www.seguranca.mg.gov.br/") for url in arquivos.values())


def test_roubos_so_desde_2019():
    escolhidos = sejusp.escolher(sejusp.links_dos_arquivos(PAGINA), "Banco Crimes Violentos")
    assert [unquote(u).rsplit("/", 1)[1][:34] for u in escolhidos] == [
        "Banco Crimes Violentos 2019 a 2023",
        "Banco Crimes Violentos 2024 a 2026",
    ]
    assert sejusp.atualizado(escolhidos) == "Novembro 2026"


def test_pagina_sem_o_arquivo_avisa():
    with pytest.raises(sejusp.PaginaMudou):
        sejusp.escolher({"Banco Furto Consumado": "x"}, "Banco Vitimas de Homicidio Consumado")


def test_so_bh_e_o_ultimo_mes_do_estado():
    de_bh, ate = sejusp.ler_csv((FIXTURES / "homicidios.csv").read_bytes())
    assert {linha["Município"] for linha in de_bh} == {"BELO HORIZONTE"}
    # Contagem teve um em novembro; BH, nenhum. Novembro conta do mesmo jeito.
    assert ate == "2026-11"


def test_arquivo_sem_as_colunas_avisa():
    with pytest.raises(sejusp.PaginaMudou):
        sejusp.ler_csv(b"Registros;Natureza;Municipio\n1;ROUBO CONSUMADO;BH\n")


def test_conector_soma_mes_a_mes():
    cliente = Cliente()
    conector = sejusp.ConectorSejusp("sejusp", cliente)
    assassinatos, roubos = conector.fetch(datetime.now(UTC))
    assert assassinatos.url.endswith("dados-abertos#assassinatos")
    meses = assassinatos.payload["meses"]
    assert {ano: sum(m) for ano, m in meses.items()} == {
        "2013": 70, "2024": 25, "2025": 27, "2026": 12,
    }  # fmt: skip
    assert len(meses["2025"]) == 12 and len(meses["2026"]) == 11
    assert meses["2026"][1] == 8
    # Só o roubo consumado conta, e o arquivo de 2012 a 2018 nem é baixado.
    assert {ano: sum(m) for ano, m in roubos.payload["meses"].items()} == {
        "2019": 2800, "2023": 700, "2025": 1000, "2026": 550,
    }  # fmt: skip
    assert roubos.payload["ate"] == "2026-11"
    assert roubos.payload["atualizado"] == "Novembro 2026"
    assert not any("2012 a 2018" in pedido for pedido in cliente.pedidos)
    [item] = conector.parse(roubos)
    assert (item.tipo, item.titulo) == ("indicador", "Roubos em BH")


def test_bh_sem_nada_no_ano_passado_avisa():
    with pytest.raises(sejusp.PaginaMudou):
        sejusp.contar([], "2026-11", "Vítimas", None)


def test_resumo_para_o_cartao():
    conector = sejusp.ConectorSejusp("sejusp", Cliente())
    linhas = [{"url": r.url, "payload": r.payload} for r in conector.fetch(datetime.now(UTC))]
    resumo = painel.preparar(linhas)
    assert resumo["assassinatos"] == {
        "ano": 2025,
        "total": 27,
        "por_100_mil": 1.1,
        "pico": {"ano": 2013, "total": 70},
        "parcial": {"ano": 2026, "ate_mes": 11, "total": 12, "antes": 25},
        "atualizado": "Novembro 2026",
        "url": linhas[0]["url"],
    }
    assert resumo["roubos"]["pico"] == {"ano": 2019, "total": 2800}
    assert resumo["roubos"]["parcial"] == {"ano": 2026, "ate_mes": 11, "total": 550, "antes": 900}


def test_ano_fechado_nao_tem_parcial():
    payload = {"ate": "2025-12", "meses": {"2024": [1] * 12, "2025": [2] * 12}}
    resumo = painel.crimes(payload)
    assert (resumo["ano"], resumo["total"], resumo["parcial"]) == (2025, 24, None)
