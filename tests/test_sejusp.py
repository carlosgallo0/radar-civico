import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from connectors import sejusp
from pipeline import painel

FIXTURES = Path(__file__).parent / "fixtures" / "sejusp"


def pacote(conjunto):
    return json.loads((FIXTURES / f"pacote_{conjunto}.json").read_text(encoding="utf-8"))


class Cliente:
    def __init__(self):
        self.pedidos = []

    def obter(self, url, maximo=None):
        self.pedidos.append(url)
        if "package_show?id=" in url:
            return json.dumps(pacote(url.rsplit("=", 1)[1])).encode()
        return (FIXTURES / url.rsplit("/", 1)[1]).read_bytes()


def test_roubos_so_desde_2019_e_so_csv():
    recursos = pacote("crimes-violentos")["result"]["resources"]
    assert [u.rsplit("/", 1)[1] for u in sejusp.escolher(recursos, "roubos")] == [
        "crimes_violentos_2019.csv",
        "crimes_violentos_2025.csv",
        "crimes_violentos_2026.csv",
    ]


def test_conjunto_sem_arquivo_avisa():
    with pytest.raises(sejusp.PortalMudou):
        sejusp.escolher([{"name": "datapackage.json", "format": "JSON"}], "assassinatos")


def test_so_bh_e_o_ultimo_mes_do_estado():
    de_bh, ate = sejusp.ler_csv((FIXTURES / "homicidio_consumado.csv").read_bytes())
    assert len(de_bh) == 10
    # Contagem teve um em novembro; BH, nenhum. Novembro conta do mesmo jeito.
    assert ate == "2026-11"


def test_codigo_de_6_ou_7_digitos_e_natureza_em_qualquer_caixa():
    antigo, _ = sejusp.ler_csv((FIXTURES / "crimes_violentos_2019.csv").read_bytes())
    novo, _ = sejusp.ler_csv((FIXTURES / "crimes_violentos_2026.csv").read_bytes())
    assert {linha["natureza"] for linha in antigo} == {"ROUBO CONSUMADO", "ROUBO TENTADO"}
    assert len(novo) == 3


def test_arquivo_sem_as_colunas_avisa():
    with pytest.raises(sejusp.PortalMudou):
        sejusp.ler_csv(b"registros;natureza;municipio\n1;ROUBO CONSUMADO;BH\n")


def test_conector_soma_mes_a_mes():
    cliente = Cliente()
    conector = sejusp.ConectorSejusp("sejusp", cliente)
    assassinatos, roubos = conector.fetch(datetime.now(UTC))
    assert assassinatos.url == "https://dados.mg.gov.br/dataset/sejusp_homicidio_consumado"
    meses = assassinatos.payload["meses"]
    assert {ano: sum(m) for ano, m in meses.items()} == {
        "2013": 70, "2024": 25, "2025": 27, "2026": 12,
    }  # fmt: skip
    assert len(meses["2025"]) == 12 and len(meses["2026"]) == 11
    assert meses["2026"][1] == 8
    assert assassinatos.payload["atualizado"] == "2026-09-01"
    # Só o roubo consumado conta, e o arquivo de 2018 nem é baixado.
    assert {ano: sum(m) for ano, m in roubos.payload["meses"].items()} == {
        "2019": 2800, "2025": 1000, "2026": 550,
    }  # fmt: skip
    assert roubos.payload["ate"] == "2026-11"
    assert not any("2018" in pedido for pedido in cliente.pedidos)
    [item] = conector.parse(roubos)
    assert (item.tipo, item.titulo) == ("indicador", "Roubos em BH")


def test_conjunto_que_sumiu_avisa():
    class Recusa(Cliente):
        def obter(self, url, maximo=None):
            return b'{"success": false}'

    with pytest.raises(sejusp.PortalMudou):
        sejusp.ConectorSejusp("sejusp", Recusa()).fetch(datetime.now(UTC))


def test_bh_sem_nada_no_ano_passado_avisa():
    with pytest.raises(sejusp.PortalMudou):
        sejusp.contar([], "2026-11", None)


def test_resumo_para_o_cartao():
    conector = sejusp.ConectorSejusp("sejusp", Cliente())
    linhas = [{"url": r.url, "payload": r.payload} for r in conector.fetch(datetime.now(UTC))]
    resumo = painel.preparar(linhas)
    anos = resumo["assassinatos"].pop("anos")
    assert [a["ano"] for a in anos] == sorted(a["ano"] for a in anos)
    assert anos[-1] == {"ano": 2025, "valor": 27}
    assert resumo["assassinatos"] == {
        "ano": 2025,
        "total": 27,
        "por_100_mil": 1.1,
        "pico": {"ano": 2013, "total": 70},
        "parcial": {"ano": 2026, "ate_mes": 11, "total": 12, "antes": 25},
        "atualizado": "2026-09-01",
        "url": linhas[0]["url"],
    }
    assert resumo["roubos"]["pico"] == {"ano": 2019, "total": 2800}
    assert resumo["roubos"]["parcial"] == {"ano": 2026, "ate_mes": 11, "total": 550, "antes": 900}


def test_ano_fechado_nao_tem_parcial():
    payload = {"ate": "2025-12", "meses": {"2024": [1] * 12, "2025": [2] * 12}}
    resumo = painel.crimes(payload)
    assert (resumo["ano"], resumo["total"], resumo["parcial"]) == (2025, 24, None)
