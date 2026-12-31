import pytest

from pipeline import metas
from pipeline.territorios import DadosMudaram


def linha(meta="Jardins de chuva", previsto="10", feito="0", explicacao="", **outros):
    return {
        "Descricao UO": "SECRETARIA MUNICIPAL DE OBRAS E INFRAESTRUTURA",
        "Descricao Funcao": "URBANISMO",
        "Descricao Acao": "Drenagem",
        "Descricao Subacao": meta,
        "Descricao Produto": "Jardim implantado",
        "Descricao Unidade de Medida": "UNIDADE",
        "Meta prevista": previsto,
        "Meta executada": feito,
        "Observacao a respeito da meta": explicacao,
        **outros,
    }


def juntar(*linhas):
    return metas.juntar(metas.padronizar(list(linhas)))


def test_numero_da_prefeitura():
    assert metas.numero("3.157") == 3157
    assert metas.numero("190.000,00") == 190000
    assert metas.numero("123,65") == 123.65
    assert metas.numero("") == 0
    with pytest.raises(DadosMudaram):
        metas.numero("dez")


def test_a_mesma_meta_em_varias_regionais_vira_uma():
    feitas, _ = juntar(linha(previsto="10", feito="4"), linha(previsto="10", feito="8"))
    assert [(m["previsto"], m["feito"], m["situacao"]) for m in feitas] == [(20, 12, "parte")]


def test_porcentagem_nao_se_soma():
    pct = {"Descricao Unidade de Medida": "PERCENTUAL DE EXECUÇÃO"}
    feitas, _ = juntar(linha(previsto="50", feito="20", **pct), linha(previsto="70", **pct))
    assert (feitas[0]["previsto"], feitas[0]["feito"]) == (60, 10)


def test_a_reforma_partiu_a_meta_em_duas_e_aqui_ela_volta_a_ser_uma():
    velha = "Meta física executada na UO nova, conforme Lei 11.801/2025 - Reforma Administrativa."
    nova = (
        "Restrição: Alteração de Demanda. Meta prevista anual zerada, visto que a previsão está "
        "na UO extinta, devido à Reforma Administrativa. Nesta UO deve-se considerar o executado."
    )
    feitas, fora = juntar(
        linha(previsto="100", feito="0", explicacao=velha),
        linha(previsto="0", feito="80", explicacao=nova),
    )
    assert (feitas[0]["feito"], feitas[0]["situacao"]) == (80, "parte")
    assert feitas[0]["explicacoes"] == ["Restrição: Alteração de Demanda."]
    assert not fora


def test_o_que_so_mudou_de_codigo_nao_conta_como_abandonado():
    feitas, fora = juntar(
        linha("A", explicacao="Execução sendo realizado no SEQUENCIAL: 5821 (Subação 34)"),
        linha("B", explicacao="Meta física executada na UE nova, conforme Lei 11.801/2025"),
        linha("C", explicacao="META FISICA INFORMADA PELA SLU."),
        linha("D", previsto="0", feito="3"),
        linha("E", explicacao="Restrição orçamentária"),
    )
    assert [(m["linha"]["meta"], m["situacao"]) for m in feitas] == [("E", "zero")]
    assert fora == {"mudou": 3, "sem_previsao": 1}


def test_quem_so_repete_a_meta_do_outro_nao_dobra_a_conta():
    feitas, _ = juntar(
        linha(previsto="4", explicacao="META FISICA INFORMADA PELA SLU"),
        linha(previsto="4", feito="2", explicacao="Restrição orçamentária"),
    )
    assert (feitas[0]["previsto"], feitas[0]["feito"]) == (4, 2)


@pytest.mark.parametrize(
    ("feito", "situacao"), [("0", "zero"), ("94", "parte"), ("95", "cumprida"), ("300", "cumprida")]
)
def test_situacao(feito, situacao):
    assert juntar(linha(previsto="100", feito=feito))[0][0]["situacao"] == situacao


def test_a_camara_fica_fora_e_coluna_que_some_avisa():
    camara = {"Descricao UO": "CÂMARA MUNICIPAL"}
    assert metas.padronizar([linha(**camara)]) == []
    sem = linha()
    del sem["Meta executada"]
    with pytest.raises(DadosMudaram):
        metas.padronizar([sem])


@pytest.mark.parametrize(
    ("texto", "motivo"),
    [
        ("", "nada"),
        ("Restrição: Administrativa.", "vaga"),
        ("Restrição: Administrativas e ou Gerenciais.", "vaga"),
        ("Restrição: Orçamentária.", "dinheiro"),
        ("Dotação orçamentária insuficiente para atender execução da meta.", "dinheiro"),
        ("Alteração de prioridade do governo", "decisao"),
        ("Contrato a ser licitado.", "atraso"),
        ("Adesão menor do que o esperado, somado à ausência de recursos.", "procura"),
        ("Problemas estruturais no local.", "outro"),
        # "Abertura orçamentária" é jargão, não falta de dinheiro.
        ("Refere-se a uma abertura orçamentária; procedeu-se com a sua inativação.", "decisao"),
    ],
)
def test_motivo(texto, motivo):
    assert metas.motivo([texto] if texto else []) == motivo


def test_nomes_de_gente():
    assert metas.nome_da_meta("INTERVENÇÃO - CABANA DO PAI TOMAZ") == (
        "Intervenção - Cabana do Pai Tomaz"
    )
    assert metas.nome_da_meta("APOIO A CRIANÇAS E SUAS FAMÍLIAS/CRAS") == (
        "Apoio a crianças e suas famílias/CRAS"
    )
    assert metas.nome_da_meta("Transporte Escolar") == "Transporte Escolar"
    assert (
        metas.nome_da_meta("E. I. - LOA 502/2025 - PPA 33/2025") == "Emenda da Câmara nº 502/2025"
    )


def test_nomes_das_obras():
    assert metas.nome_da_obra("RUA ZINIA - AMPLIAÇÃO DE PONTE") == "Rua Zínia: ampliação de ponte"
    assert metas.nome_da_obra("CERSAM VENDA NOVA - O.P. 15/16 - EMP 112") == "CERSAM Venda Nova"
    assert metas.nome_da_obra("CENTRO DE SAUDE DIAMANTE II - CONSTRUCAO - PPP") == (
        "Centro de Saúde Diamante II: construção"
    )
    assert metas.nome_da_obra("RUA BRAGA - BAIRRO TUPI A - DRENAGEM (ANTIGA B)") == (
        "Rua Braga: Bairro Tupi A, drenagem"
    )


def test_fica_a_versao_mais_nova_de_cada_ano_fechado():
    def recurso(nome, quando):
        return {"name": nome, "last_modified": quando, "datastore_active": True}

    achados = metas.balancos(
        [
            recurso("2024 - 3º Q - Execução de Metas Físicas Versão 1", "2025-02-06"),
            recurso("2024 - 3º Q - Execução de Metas Físicas Versão 2", "2025-02-24"),
            recurso("2025 - 3º Q - Execução de Metas Físicas - Versão 1", "2026-02-02"),
            recurso("2026 - 2º Q - Execução de Metas Físicas - Versão 1", "2026-09-16"),
        ]
    )
    assert {a: r["last_modified"] for a, r in achados.items()} == {
        2024: "2025-02-24",
        2025: "2026-02-02",
    }


def test_montar_guarda_o_placar_de_todos_os_anos_e_as_metas_do_ultimo():
    antigo = {
        "Nome": "SECRETARIA",
        "Nome_acao": "A",
        "Nome_subacao": "B",
        "Produto": "C",
        "Unidade_Medida": "UNIDADE",
        "Quant.Orcada": "2",
        "Quant.Executada": "2",
        "Justificativa": None,
    }
    dados = metas.montar(
        {2022: [antigo], 2025: [linha(feito="1", explicacao="Restrição orçamentária")]},
        "2026-02-02",
        "2026-12-31",
    )
    assert dados["ano"] == 2025
    assert dados["anos"] == {
        2022: {"cumprida": 1, "parte": 0, "zero": 0},
        2025: {"cumprida": 0, "parte": 1, "zero": 0},
    }
    assert dados["metas"][0] == {
        "nome": "Jardins de chuva",
        "produto": "jardim implantado",
        "area": "Ruas, praças e trânsito",
        "orgao": "Secretaria municipal de obras e infraestrutura",
        "previsto": 10,
        "feito": 1,
        "situacao": "parte",
        "explicacoes": ["Restrição orçamentária"],
        "motivo": "dinheiro",
    }


def test_area_nova_avisa():
    with pytest.raises(DadosMudaram):
        metas.area({"funcao": "ENERGIA", "orgao": "X"})


def test_obras_viram_pontos_no_mapa():
    quadrado = [[0, 0], [100, 0], [100, 100], [0, 100], [0, 0]]
    geometria = {"type": "MultiPolygon", "coordinates": [[quadrado]]}

    def obra(situacao):
        return {
            "properties": {
                "NOME_PO": "UPA OESTE",
                "TEMATICA": "Saúde",
                "REGIONAL": "Oeste",
                "STATUS": situacao,
            },
            "geometry": geometria,
        }

    proj = metas.Projecao([{"geometry": geometria}])
    feitas = metas.obras([obra("Em Execução de Obra"), obra("Concluído")], proj)
    assert len(feitas) == 1
    assert (feitas[0]["x"], feitas[0]["situacao"]) == (round(proj.largura / 2, 1), "em_obra")
    with pytest.raises(DadosMudaram):
        metas.obras([obra("Paralisado")], proj)
