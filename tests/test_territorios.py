import pytest

from pipeline import territorios


def quadrado(codigo, x):
    anel = [[x, 0], [x + 1000, 0], [x + 1000, 1000], [x, 1000], [x, 0]]
    return {
        "properties": {"IDENT_TERRITORIO_GEST_COMPART": codigo},
        "geometry": {"type": "MultiPolygon", "coordinates": [[anel]]},
    }


def setor(codigo, bairro, gente):
    return {
        "properties": {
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
        "2026-12-21",
        "2026-12-30",
    )
    leste, oeste = dados["territorios"]
    assert leste["bairros"] == ["Alto Vera Cruz", "Taquaril", "Granja de Freitas"]
    assert leste["moradores"] == 640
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
