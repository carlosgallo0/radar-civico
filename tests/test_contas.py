from datetime import UTC, date, datetime

import pytest

from connectors.siconfi import ConectorSiconfi
from pipeline import banco, contas, exportar, fontes
from tests.test_siconfi import Cliente


def ler(ente):
    return ConectorSiconfi("siconfi", Cliente())._ler(ente, date(2026, 12, 10))


def linha(conta, previsto, realizado):
    return {conta: {"previsto": previsto, "realizado": realizado}}


CONTAS = {
    **linha("ReceitasExcetoIntraOrcamentarias", 1000, 800),
    **linha("ReceitasCorrentes", 700, 500),
    **linha("DespesasExcetoIntraOrcamentarias", 900, 600),
    **linha("JurosEEncargosDaDivida", 100, 50),
    **linha("AmortizacaoDaDivida", 200, 150),
    **linha("Investimentos", 80, 20),
}


def test_minas():
    pronto = contas.preparar_ente(ler("mg"))
    assert (pronto["orcamento"]["mes"], pronto["folha"]["mes"]) == ("outubro", "agosto")
    assert pronto["orcamento"]["corrido"] == pytest.approx(10 / 12)
    assert pronto["divida"]["limite"] == pytest.approx(200)
    assert pronto["divida"]["percentual"] == 144.42
    assert [a["nome"] for a in pronto["areas"][:2]] == ["Previdência social", "Segurança pública"]


def test_uniao_sem_a_divida():
    estado, uniao = (contas._resumo(ente, CONTAS) for ente in ("mg", "br"))
    assert estado["Gastou"] == {"previsto": 900, "realizado": 600}
    assert uniao["Gastou"] == {"previsto": 600, "realizado": 400}
    assert uniao["Arrecadou"] == {"previsto": 700, "realizado": 500}


def test_sem_o_ano_anterior_nao_compara():
    assert {x["antes"] for x in contas._orcamento("bh", CONTAS, None)} == {None}


def test_de_onde_veio_o_dinheiro():
    origens = contas.preparar_ente(ler("mg"))["origens"]
    assert origens["fontes"][0]["nome"] == "Impostos e taxas"
    total = sum(f["valor"] for f in origens["fontes"])
    assert total == pytest.approx(113053897936.95)
    # O imposto a imposto de Minas vem sem descontar a parte das cidades: não soma, não abre.
    assert origens["fontes"][0]["partes"] == []
    assert round(origens["icms"], 2) == 0.74


def test_imposto_que_soma_abre():
    dados = {
        "ente": "bh",
        "contas": CONTAS,
        "receitas": {"ReceitaTributaria": 500, "ReceitasDeOperacoesDeCredito": 4},
        "tributos": {
            "ISSLiquidoExcetoTransferenciasEFUNDEB": 300, "OutrasReceitasTributarias": 200,
        },
    }  # fmt: skip
    origens = contas.preparar_origens(dados)
    assert [(f["nome"], f["valor"]) for f in origens["fontes"]] == [
        ("Impostos e taxas", 500), ("Outras fontes", 300),
    ]  # fmt: skip
    assert [p["valor"] for p in origens["fontes"][0]["partes"]] == [300, 200]


def test_uniao_nao_conta_emprestimo_como_receita():
    receitas = {"ReceitaTributaria": 200, "ReceitaDeContribuicoes": 250,
                "ReceitasDeOperacoesDeCredito": 300}  # fmt: skip
    tributos = {"ContribuicaoEmpregadoresETrabalhadoresParaSeguridadeSocial": 100}
    dados = {"ente": "br", "contas": CONTAS, "receitas": receitas, "tributos": tributos}
    fontes_ = contas.preparar_origens(dados)["fontes"]
    assert [(f["nome"], f["valor"]) for f in fontes_] == [
        ("Contribuições", 250), ("Impostos e taxas", 200), ("Outras fontes", 50),
    ]  # fmt: skip
    assert [p["nome"] for p in fontes_[0]["partes"]] == ["Cofins e outras", "INSS"]


def test_leitura_antiga_sem_receitas():
    dados = ler("mg")
    del dados["receitas"], dados["tributos"]
    assert contas.preparar_ente(dados)["origens"] is None


def area(nome, **partes):
    partes = [{"nome": n, "valor": v} for n, v in partes.items()]
    return {"nome": nome, "valor": sum(p["valor"] for p in partes), "partes": partes}


def test_divida_sai_dos_encargos():
    encargos = {
        "Serviço da Dívida Interna": 60, "Transferências": 30, "Outros Encargos Especiais": 10,
    }  # fmt: skip
    prontas = contas.preparar_areas([area("Encargos Especiais", **encargos)])
    assert [(a["nome"], a["valor"], a["divida"]) for a in prontas] == [
        ("Dívida", 60, True), ("Repasses e outros encargos", 40, False),
    ]  # fmt: skip
    assert [p["nome"] for p in prontas[1]["partes"]] == ["Repasses a estados e cidades", "Outros"]


def test_encargos_sem_as_partes_nao_fingem_separar():
    [unica] = contas.preparar_areas([{"nome": "Encargos Especiais", "valor": 10, "partes": []}])
    assert (unica["nome"], unica["divida"]) == ("Dívida e outros encargos", False)


def test_partes_pequenas_viram_outros():
    partes = area("Saúde", **{"Atenção Básica": 70, "FU10 - Administração Geral": 29.5, "X": 0.5})
    [pronta] = contas.preparar_areas([partes])
    assert [p["nome"] for p in pronta["partes"]] == [
        "Postos e atenção básica", "Administração geral", "Outros",
    ]  # fmt: skip
    assert sum(p["valor"] for p in pronta["partes"]) == pronta["valor"]


def test_parte_que_e_quase_tudo_nao_abre():
    [pronta] = contas.preparar_areas([area("Transporte", Aéreo=99, Rodoviário=1)])
    assert pronta["partes"] == []


def test_divida_mostra_o_que_sobra():
    divida = {
        "DividaConsolidada": 100, "DividaConsolidadaLiquida": 80, "PercentualDaDCLSobreARCL": 545,
        "RGF2EmprestimosInternos": 70, "RGF2EmprestimosExternos": 0,
    }  # fmt: skip
    pronta = contas.preparar_divida(divida, 10)
    assert [(p["nome"], p["valor"]) for p in pronta["partes"]] == [
        ("Empréstimos no Brasil", 70), ("Outras dívidas", 30),
    ]  # fmt: skip
    assert (pronta["por_habitante"], pronta["limite"]) == (10, None)


def test_do_banco_ao_site(conn, em_dezembro):
    fontes.sincronizar(conn, fontes.carregar())
    conector = ConectorSiconfi("siconfi", Cliente())
    raws = conector.fetch(em_dezembro)
    banco.gravar(conn, raws, [item for raw in raws for item in conector.parse(raw)])
    assert exportar.ler(conn)["contas"].keys() == {"bh", "mg", "br"}


def test_sem_coleta_fica_vazio():
    agora = datetime(2026, 12, 10, 20, tzinfo=UTC)
    assert exportar.montar([], [], [], [], {}, [], [], [], agora)["contas"] == {}


def test_relatorio_estragado_nao_derruba_os_outros():
    linhas = [
        {"url": "https://x.example/1", "payload": {"ente": "bh"}},
        {"url": "https://x.example/2", "payload": ler("mg")},
    ]
    agora = datetime(2026, 12, 10, 20, tzinfo=UTC)
    dados = exportar.montar([], [], [], [], {}, [], [], [], agora, siconfi=linhas)
    assert dados["contas"].keys() == {"mg"}
