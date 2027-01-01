import json
from copy import deepcopy
from datetime import UTC, date, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from connectors import siconfi
from connectors.siconfi import ConectorSiconfi, SiconfiMudou

FIXTURE = Path(__file__).parent / "fixtures" / "siconfi_mg.json"
MINAS = json.loads(FIXTURE.read_text(encoding="utf-8"))
TOTAL = 95138493516.47


class Cliente:
    """Responde com os relatórios de Minas. Em `faltam`, os que ainda não saíram."""

    def __init__(self, faltam=()):
        self.faltam = faltam
        self.pedidos = []

    def obter(self, url):
        partes = urlsplit(url)
        q = {k: v[0] for k, v in parse_qs(partes.query).items()}
        relatorio = partes.path.rsplit("/", 1)[-1]
        self.pedidos.append((relatorio, q["an_exercicio"], q["nr_periodo"], q["no_anexo"][-2:]))
        if (relatorio, q["nr_periodo"]) in self.faltam:
            return b'{"items": [], "hasMore": false}'
        linhas = MINAS[f"{relatorio}{int(q['no_anexo'][-2:])}"]
        return json.dumps({"items": linhas, "hasMore": False}).encode()


@pytest.mark.parametrize(
    ("hoje", "meses", "esperado"),
    [
        (date(2026, 12, 10), 2, [(2026, 5), (2026, 4), (2026, 3), (2026, 2)]),
        (date(2027, 1, 15), 2, [(2026, 6), (2026, 5), (2026, 4), (2026, 3)]),
        (date(2027, 5, 2), 4, [(2027, 1), (2026, 3), (2026, 2), (2026, 1)]),
    ],
)
def test_so_periodos_que_ja_acabaram(hoje, meses, esperado):
    assert list(siconfi.periodos(hoje, meses)) == esperado


def test_orcamento():
    contas = siconfi.ler_contas(MINAS["rreo1"])
    assert contas["DespesasExcetoIntraOrcamentarias"] == {
        "previsto": 138538376694.02, "realizado": TOTAL,
    }  # fmt: skip
    assert contas["ReceitasExcetoIntraOrcamentarias"]["realizado"] == 113053897936.95


def test_orcamento_sem_uma_conta_avisa():
    linhas = [r for r in MINAS["rreo1"] if r["cod_conta"] != "Investimentos"]
    with pytest.raises(SiconfiMudou, match="Investimentos"):
        siconfi.ler_contas(linhas)


def test_receitas():
    receitas = siconfi.ler_receitas(MINAS["rreo1"])
    assert round(receitas["ReceitaTributaria"] / 1e9, 1) == 62.7
    assert round(receitas["AlienacaoDeBens"] / 1e9, 1) == 8.4
    with pytest.raises(SiconfiMudou):
        siconfi.ler_receitas([])


def test_tributos_so_os_meses_deste_ano():
    icms = "ICMSLiquidoExcetoTransferenciasEFUNDEB"
    assert round(siconfi.ler_tributos(MINAS["rreo3"], 5)[icms] / 1e9, 1) == 74.9
    linhas = [
        {"cod_conta": icms, "coluna": coluna, "valor": 1}
        for coluna in ("<MR>", "<MR-1>", "<MR-2>", "TOTAL (ÚLTIMOS 12 MESES)")
    ]
    assert siconfi.ler_tributos(linhas, 1) == {icms: 2}


def test_areas_somam_o_total():
    areas = siconfi.ler_areas(MINAS["rreo2"], TOTAL)
    assert sum(a["valor"] for a in areas) == pytest.approx(TOTAL)
    [saude] = [a for a in areas if a["nome"] == "Saúde"]
    assert sum(p["valor"] for p in saude["partes"]) == pytest.approx(saude["valor"])
    assert "Atenção Básica" in [p["nome"] for p in saude["partes"]]


def test_area_que_nao_soma_avisa():
    with pytest.raises(SiconfiMudou):
        siconfi.ler_areas([r for r in MINAS["rreo2"] if r["conta"] != "Educação"], TOTAL)


def test_subarea_que_nao_soma_fica_de_fora():
    linhas = [r for r in MINAS["rreo2"] if r["conta"] != "Atenção Básica"]
    areas = {a["nome"]: a["partes"] for a in siconfi.ler_areas(linhas, TOTAL)}
    assert areas["Saúde"] == []
    assert areas["Educação"]


def test_folha():
    folha = siconfi.ler_folha(MINAS["rgf1"])
    assert (folha["percentual"], folha["maximo"], folha["prudencial"]) == (47.36, 49, 46.55)
    assert folha["valor"] == 55757355166.5


def test_folha_da_uniao_deixa_de_fora_o_df_e_os_antigos_territorios():
    folha = siconfi.ler_folha(MINAS["rgf1_uniao"])
    assert round(folha["percentual"], 1) == 18.5
    assert round(folha["maximo"], 1) == 37.9


def test_folha_incompleta():
    assert siconfi.ler_folha(MINAS["rgf1"][:1]) is None


def test_divida_do_quadrimestre_certo():
    divida = siconfi.ler_divida(MINAS["rgf2"], 2)
    assert divida["DividaConsolidada"] == 214022832317.95
    with pytest.raises(SiconfiMudou):
        siconfi.ler_divida(MINAS["rgf2"], 3)


def test_fetch_e_parse(monkeypatch):
    class Dezembro(datetime):
        """A fixture é de 2026: sem fixar o dia, o teste quebra quando o quadrimestre vira."""

        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 10, 12, tzinfo=tz)

    monkeypatch.setattr(siconfi, "datetime", Dezembro)
    conector = ConectorSiconfi("siconfi", Cliente())
    raws = conector.fetch(Dezembro.now(UTC))
    assert [r.payload["ente"] for r in raws] == ["bh", "mg", "br"]
    assert len({r.url for r in raws}) == 3
    [item] = conector.parse(raws[1])
    assert (item.tipo, item.titulo) == ("indicador", "Contas públicas: Minas Gerais")


def test_relatorio_atrasado_usa_o_anterior():
    cliente = Cliente(faltam={("rreo", "5")})
    dados = ConectorSiconfi("siconfi", cliente)._ler("mg", date(2026, 12, 10))
    assert dados["rreo"] == {"ano": 2026, "bimestre": 4}
    assert ("rreo", "2025", "4", "01") in cliente.pedidos  # compara com os mesmos meses


def test_nada_recente_avisa():
    cliente = Cliente(faltam={("rreo", str(n)) for n in range(1, 7)})
    with pytest.raises(SiconfiMudou, match="recente"):
        ConectorSiconfi("siconfi", cliente)._ler("mg", date(2026, 12, 10))


def test_relatorio_pela_metade_avisa():
    class Pela_metade(Cliente):
        def obter(self, url):
            return json.dumps({**json.loads(super().obter(url)), "hasMore": True}).encode()

    with pytest.raises(SiconfiMudou, match="metade"):
        ConectorSiconfi("siconfi", Pela_metade()).fetch(datetime.now(UTC))


def test_fixture_nao_muda_entre_testes():
    copia = deepcopy(MINAS["rreo2"])
    siconfi.ler_areas(MINAS["rreo2"], TOTAL)
    assert copia == MINAS["rreo2"]
