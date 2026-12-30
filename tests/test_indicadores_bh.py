import json
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from connectors import indicadores_bh as bh
from pipeline import painel

SERIES = (Path(__file__).parent / "fixtures/indicadores_bh/series.json").read_bytes()
AGORA = datetime.now(UTC)
# Uma linha por pessoa, só com a regional: é tudo o que o robô pede.
PESSOAS = ["CENTRO SUL"] * 5 + ["NOROESTE"] * 3 + ["BARREIRO", "NÃO GEORREFERENCIADO"]


def recurso(nome, id_, ativo=True):
    return {"name": nome, "id": id_, "datastore_active": ativo}


CONJUNTOS = {
    bh.ODS: [
        recurso("2025 - Indicadores ODS", "velho"),
        recurso("2026 - Indicadores ODS", "novo"),
        recurso("2027 - Indicadores ODS", "sem-tabela", ativo=False),
    ],
    bh.RUA: [
        recurso("DICIONARIO POPULAÇÃO DE RUA DE BELO HORIZONTE", "dicionario", ativo=False),
        recurso("08/2025 - POPULAÇÃO RUA NO CADASTRO ÚNICO", "ago-25"),
        recurso("12/2025 - POPULAÇÃO RUA NO CADASTRO ÚNICO", "dez-25"),
        recurso("DESATIVADO - 08/2026 - POPULAÇÃO RUA NO CADASTRO ÚNICO", "errado"),
        recurso("08/2026 - POPULAÇÃO RUA NO CADASTRO ÚNICO", "ago-26"),
        recurso("08/2026 - DESATIVADO - POPULAÇÃO RUA NO CADASTRO ÚNICO", "errado"),
    ],
}


class Cliente:
    def __init__(self, series=SERIES, pessoas=PESSOAS):
        self.series, self.pessoas, self.pedidos = series, pessoas, []

    def obter(self, url):
        campos = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        self.pedidos.append(campos)
        if "package_show" in url:
            return json.dumps(
                {"success": True, "result": {"resources": CONJUNTOS[campos["id"]]}}
            ).encode()
        if campos["resource_id"] == "novo":
            return self.series
        total = {"ago-25": 8, "ago-26": len(self.pessoas)}[campos["resource_id"]]
        linhas = [] if campos["limit"] == "0" else [{"REGIONAL": p} for p in self.pessoas]
        return json.dumps({"success": True, "result": {"total": total, "records": linhas}}).encode()


def test_series_da_cidade():
    cliente = Cliente()
    conector = bh.ConectorIndicadoresBH("indicadores_bh", cliente)
    [raw] = conector.fetch(AGORA)
    assert raw.url == f"https://dados.pbh.gov.br/dataset/{bh.ODS}"
    series = raw.payload["series"]
    assert set(series) == {*bh.SERIES, *bh.PARTES}
    assert series["bebes"]["anos"] == {"2023": 10.37, "2024": 10.7, "2025": 11.02}
    assert series["bebes"]["preliminar"] and not series["reciclagem"]["preliminar"]
    # A nota diz "Dados de 2022 são preliminares", e o último ano é 2024.
    assert not series["inundacao"]["preliminar"]
    # O Ideb sai de dois em dois anos.
    assert series["ideb_finais"]["anos"] == {"2023": 4.7, "2025": 5.2}
    # Cada território é assunto do mapa: não é pedido aqui.
    assert not any("TGC" in t for t in json.loads(cliente.pedidos[-1]["filters"])["TIPO_DESAGREGA"])
    [item] = conector.parse(raw)
    assert item.tipo == "indicador"


def test_feminicidio_separa_morte_de_tentativa():
    series = bh.series(json.loads(SERIES)["result"]["records"])
    assert series["feminicidio"]["anos"]["2025"] == 18
    assert series["feminicidio_tentado"]["anos"]["2025"] == 31


def test_cultura_por_regional():
    linhas = json.loads(SERIES)["result"]["records"]
    cultura = bh.regionais(linhas)["cultura_a_pe"]
    assert cultura["ano"] == 2025 and len(cultura["valores"]) == 10
    assert (cultura["valores"]["Hipercentro"], cultura["valores"]["Barreiro"]) == (98.53, 11.63)
    with pytest.raises(bh.PortalMudou, match="regional"):
        bh.regionais([x for x in linhas if x["TIPO_DESAGREGA"] == "MUNICÍPIO"])


def test_leitura_pela_metade_avisa():
    lido = json.loads(SERIES)
    lido["result"]["total"] += 1
    with pytest.raises(bh.PortalMudou, match="linhas"):
        cliente = Cliente(series=json.dumps(lido).encode())
        bh.ConectorIndicadoresBH("indicadores_bh", cliente).fetch(AGORA)


def test_valor_que_falta_nao_vira_zero():
    linhas = json.loads(SERIES)["result"]["records"]
    sem_2024 = ("O03-I05", "2024")
    faltam = [x | {"VALOR": "-"} if (x["CODIND"], x["ANO"]) == sem_2024 else x for x in linhas]
    assert "2024" not in bh.series(faltam)["bebes"]["anos"]


def test_indicador_que_sumiu_avisa():
    linhas = [x for x in json.loads(SERIES)["result"]["records"] if x["CODIND"] != "O12-I02"]
    with pytest.raises(bh.PortalMudou, match="O12-I02"):
        bh.series(linhas)


def test_portal_que_recusa_avisa():
    class Recusa(Cliente):
        def obter(self, url):
            return b'{"success": false}'

    for conector in (bh.ConectorIndicadoresBH, bh.ConectorRuaBH):
        with pytest.raises(bh.PortalMudou):
            conector("x", Recusa()).fetch(AGORA)


def test_rua_conta_e_nao_guarda_ninguem():
    cliente = Cliente()
    conector = bh.ConectorRuaBH("rua_bh", cliente)
    [raw] = conector.fetch(AGORA)
    # O mesmo mês de cada ano: dezembro fica de fora, e os desativados também.
    assert raw.payload == {
        "indicador": "rua",
        "totais": {"2025-08": 8, "2026-08": 10},
        "regionais": {"Centro-Sul": 5, "Noroeste": 3, "Barreiro": 1},
        "sem_regional": 1,
    }
    # LGPD: nenhuma outra coluna da pessoa é pedida.
    assert {p["fields"] for p in cliente.pedidos if p.get("limit", "0") != "0"} == {"REGIONAL"}
    assert conector.parse(raw)[0].tipo == "indicador"


def test_rua_com_regional_desconhecida_avisa():
    with pytest.raises(bh.PortalMudou):
        bh.ConectorRuaBH("rua_bh", Cliente(pessoas=["R1", "R2", "BARREIRO"])).fetch(AGORA)


def test_resumo_para_os_cartoes():
    raws = [
        *bh.ConectorIndicadoresBH("indicadores_bh", Cliente()).fetch(AGORA),
        *bh.ConectorRuaBH("rua_bh", Cliente()).fetch(AGORA),
    ]
    resumo = painel.preparar([{"url": r.url, "payload": r.payload} for r in raws])
    assert resumo["cidade"]["series"]["bebes"] == {
        "anos": [
            {"ano": 2023, "valor": 10.37},
            {"ano": 2024, "valor": 10.7},
            {"ano": 2025, "valor": 11.02},
        ],
        "preliminar": True,
    }
    assert resumo["rua"]["mes"] == "2026-08"
    assert resumo["rua"]["anos"] == [{"ano": 2025, "valor": 8}, {"ano": 2026, "valor": 10}]
    assert resumo["rua"]["url"] == "https://dados.pbh.gov.br/dataset/populacao-de-rua"
