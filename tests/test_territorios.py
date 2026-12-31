import pytest

from pipeline import territorios


def quadrado(codigo, x):
    anel = [[x, 0], [x + 1000, 0], [x + 1000, 1000], [x, 1000], [x, 0]]
    return {
        "properties": {"IDENT_TERRITORIO_GEST_COMPART": codigo},
        "geometry": {"type": "MultiPolygon", "coordinates": [[anel]]},
    }


def setor(codigo, bairro, gente, id_="1"):
    return {
        "properties": {
            "COD_SETOR": id_,
            "TGC_CONSIDERADA_SETOR": codigo,
            "BAIRRO_CONSIDERADO_SETOR": bairro,
            "QT_TOT_PESSOAS_RES_DOMC": gente,
        }
    }


def registro(tipo, categoria, ano, valor):
    return {"TIPO_DESAGREGA": tipo, "CATEGORIA": categoria, "ANO": str(ano), "VALOR": valor}


def test_o_codigo_vira_nome_de_gente():
    assert territorios.nome("NE5") == "Nordeste 5"
    assert territorios.nome("N1") == "Norte 1"
    assert territorios.nome("HC1") == "Hipercentro"


def test_territorio_leva_os_maiores_bairros_e_os_moradores():
    setores = [
        setor("L4", "Taquaril", 100),
        setor("L4", "Alto Vera Cruz", 300),
        setor("L4", "Taquaril", 150),
        setor("L4", "Granja de Freitas", 90),
        setor("L4", "Pequeno", None),
        setor("O1", "Prado", 40),
    ]
    dados = territorios.montar(
        {"features": [quadrado("O1", 0), quadrado("L4", 1000)]},
        {"features": setores},
        {},
        {},
        "2026-12-21",
        "2026-12-30",
    )
    leste, oeste = dados["territorios"]
    assert leste["bairros"] == ["Alto Vera Cruz", "Taquaril", "Granja de Freitas"]
    assert leste["moradores"] == 640
    assert dados["bairros"]["Prado"] == ["O1"]
    assert "Pequeno" not in dados["bairros"]
    assert oeste["d"].startswith("M") and oeste["d"].endswith("Z")
    assert dados["altura"] == 150


def test_serie_alinha_os_anos_e_deixa_vazio_onde_falta():
    registros = [registro("MUNICÍPIO", "Belo Horizonte", a, "10,5") for a in (2024, 2025)]
    registros += [registro("TERRITORIAL - TGC", f"X{n}", 2025, "3,257") for n in range(40)]
    registros += [
        registro("TERRITORIAL - TGC", "X0", 2024, "0"),
        registro("TERRITORIAL - REGIONAL", "Leste", 2025, "9"),
    ]
    s = territorios.serie(registros)
    assert s["anos"] == [2024, 2025]
    assert s["bh"] == [10.5, 10.5]
    assert s["territorios"]["X0"] == [0.0, 3.26]  # zero é número, não falta
    assert s["territorios"]["X1"] == [None, 3.26]
    assert "Leste" not in s["territorios"]


def test_sem_os_40_territorios_avisa():
    with pytest.raises(territorios.DadosMudaram):
        territorios.serie([registro("MUNICÍPIO", "Belo Horizonte", 2025, "10")])


def test_bairro_dividido_vai_primeiro_para_onde_mora_mais_gente():
    gente = territorios.bairros(
        [setor("L2", "Sagrada", 60), setor("L3", "Sagrada", 900), setor("L1", "Sagrada", 10)]
    )
    assert territorios.onde_fica(gente) == {"Sagrada": ["L3", "L2"]}


def linha_de_renda(id_, casas, media):
    return {"CD_SETOR": id_, "V06001": casas, "V06004": media}


def test_renda_pesa_pelas_casas_e_ignora_o_setor_escondido():
    setores = [setor(f"X{n}", "B", 1, str(n)) for n in range(40)]
    setores += [setor("X0", "B", 1, "a"), setor("X0", "B", 1, "b")]
    linhas = [linha_de_renda(str(n), "100", "2000.0") for n in range(40)]
    linhas += [linha_de_renda("a", "300", "4000.0"), linha_de_renda("b", "3", "X")]
    r = territorios.renda(setores, linhas, 2150.4)
    assert r["territorios"]["X0"] == [3500]
    assert r["territorios"]["X1"] == [2000]
    assert r["bh"] == [2150]


def test_renda_que_nao_fecha_com_a_da_cidade_avisa():
    setores = [setor(f"X{n}", "B", 1, str(n)) for n in range(40)]
    linhas = [linha_de_renda(str(n), "100", "2000") for n in range(40)]
    with pytest.raises(territorios.DadosMudaram):
        territorios.renda(setores, linhas, 4000)


def obra(status, x, largura=100, tema="Saúde"):
    anel = [[x, 10], [x + largura, 10], [x + largura, 90], [x, 90], [x, 10]]
    return {
        "properties": {"STATUS": status, "TEMATICA": tema},
        "geometry": {"type": "MultiPolygon", "coordinates": [[anel]]},
    }


def test_obra_conta_no_territorio_onde_esta_e_nos_dois_se_atravessa():
    desenho = [quadrado("O1", 0), quadrado("L4", 1000)]
    r = territorios.obras(
        desenho,
        [
            obra("Em Execução de Obra", 100),
            obra("Paralisado", 950, tema="Lazer"),
            obra("Paralisado", 1200, tema="Educação"),
            obra("Concluído", 100),
        ],
    )
    assert r["bh"] == {"em_obra": 1, "paradas": 2}
    assert r["territorios"]["O1"] == {"em_obra": ["Saúde"], "paradas": ["Lazer"]}
    assert r["territorios"]["L4"] == {"em_obra": [], "paradas": ["Educação", "Lazer"]}


def test_dentro_respeita_o_buraco():
    fora = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]
    buraco = [[4, 4], [6, 4], [6, 6], [4, 6], [4, 4]]
    area = {"type": "MultiPolygon", "coordinates": [[fora, buraco]]}
    assert territorios.dentro(1, 1, area)
    assert not territorios.dentro(5, 5, area)
    assert not territorios.dentro(11, 5, area)
