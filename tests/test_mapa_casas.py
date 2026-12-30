from pathlib import Path

import pytest

from pipeline import cultura, mapa_casas
from pipeline.bacias import ler_json
from pipeline.mapa_casas import Endereco

FIXTURES = Path(__file__).parent / "fixtures"


def carregar(nome: str) -> list[dict]:
    return ler_json((FIXTURES / nome).read_bytes())["features"]


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        (
            "Avenida Afonso Pena, 1537 - Centro",
            Endereco("AVENIDA", "AFONSO PENA", 1537, "Centro"),
        ),
        ("Av. Afonso Pena, 1.377 – Centro", Endereco("AVENIDA", "AFONSO PENA", 1377, "Centro")),
        (
            "Praça da Liberdade, 450 - Funcionários",
            Endereco("PRACA", "DA LIBERDADE", 450, "Funcionários"),
        ),
        ("Rua Istambul 345 - Braúnas", Endereco("RUA", "ISTAMBUL", 345, "Braúnas")),
        (
            "Rua Prof. Djalma Guimarães, 161 - Mangabeiras",
            Endereco("RUA", "PROFESSOR DJALMA GUIMARAES", 161, "Mangabeiras"),
        ),
        (
            "Avenida Otacílio Negrão de Lima, n° 2640 - São Luiz",
            Endereco("AVENIDA", "OTACILIO NEGRAO DE LIMA", 2640, "São Luiz"),
        ),
        ("Rua Versília, s/n - Pampulha", Endereco("RUA", "VERSILIA", None, "Pampulha")),
        (
            "Rua Marcos Donato de Lima, 420 – Bairro Ribeiro de Abreu",
            Endereco("RUA", "MARCOS DONATO DE LIMA", 420, "Ribeiro de Abreu"),
        ),
        ("Jardim Canadá, Nova Lima", None),
    ],
)
def test_separar(texto, esperado):
    assert mapa_casas.separar(texto) == esperado


def test_filtro_pede_a_mesma_rua_perto_do_numero():
    e = Endereco("RUA", "DA BAHIA", 1201, None)
    assert mapa_casas.filtro(e) == (
        "DESC_TIPO_LOGRADOURO='RUA' AND NOME_LOGRADOURO='DA BAHIA'"
        " AND NUMERO_IMOVEL BETWEEN 1141 AND 1261"
    )
    assert "LIKE '%DA BAHIA%'" in mapa_casas.filtro(e, parecido=True)
    sem_numero = Endereco("PRACA", "D'ABADIA", None, None)
    assert mapa_casas.filtro(sem_numero) == (
        "DESC_TIPO_LOGRADOURO='PRACA' AND NOME_LOGRADOURO='D''ABADIA'"
    )


def test_escolher_o_numero_exato_e_o_vizinho():
    features = carregar("bhmap_endereco.json")
    exato = mapa_casas.escolher(Endereco("AVENIDA", "AFONSO PENA", 1537, None), features)
    assert exato == {
        "bairro": "Centro",
        "regional": "Centro-Sul",
        "utm": [611561.9, 7796357.7],
        "ponto": "endereco",
    }
    perto = mapa_casas.escolher(Endereco("AVENIDA", "AFONSO PENA", 1530, None), features)
    assert perto["ponto"] == "vizinho"
    assert perto["utm"] == exato["utm"]
    assert mapa_casas.escolher(Endereco("AVENIDA", "AFONSO PENA", 1530, None), []) is None


def test_sem_numero_vale_o_meio_da_rua():
    features = carregar("bhmap_endereco.json")
    meio = mapa_casas.escolher(Endereco("AVENIDA", "AFONSO PENA", None, None), features)
    assert meio["ponto"] == "logradouro"
    assert meio["regional"] == "Centro-Sul"


def test_nome_proprio_deixa_as_preposicoes_minusculas():
    assert mapa_casas._nome_proprio("CENTRO-SUL") == "Centro-Sul"
    assert mapa_casas._nome_proprio("RUA DOS INDUSTRIARIOS") == "Rua dos Industriarios"
    assert mapa_casas._nome_proprio(None) is None


def test_equipamento_pelo_nome():
    equipamentos = carregar("bhmap_equipamentos.json")
    achado = mapa_casas.equipamento("Centro Cultural Venda Nova", equipamentos)
    assert achado["ponto"] == "equipamento"
    assert achado["endereco"].startswith("Rua Jose Ferreira dos Santos")
    # Uma palavra só não basta: "Cinema" não é o Cine Santa Tereza.
    assert mapa_casas.equipamento("Venda", equipamentos) is None
    assert mapa_casas.equipamento("Teatro Marília", equipamentos) is None


def evento(casa, secao="dia", endereco=None, titulo="Show"):
    return {"casa": casa, "secao": secao, "endereco": endereco, "titulo": titulo}


def test_casas_da_agenda_com_o_endereco_mais_comum():
    radar = {
        "eventos": [
            evento("Sesc Palladium", endereco="Rua Rio de Janeiro, 1046 - Centro"),
            evento("Sesc Palladium", endereco="Rua Rio de Janeiro, 1046 - Centro"),
            evento("Sesc Palladium", endereco="Rua Rio de Janeiro, 1046"),
            evento("Café com Letras", secao="cartaz"),
            evento("Rua Guapira, 117 – Dom Bosco"),
            evento(None, secao="programacao", titulo="Teatro Marília"),
            # Nome antigo, de um radar.json de antes do acerto na agenda.
            evento("Centro Cultural Unimed BH Minas"),
        ]
    }
    assert mapa_casas.casas_da_agenda(radar) == {
        "Sesc Palladium": "Rua Rio de Janeiro, 1046 - Centro",
        "Café com Letras": None,
        "Centro Cultural Unimed-BH Minas": None,
        "Teatro Marília": None,
    }


def achar_falso(e: Endereco) -> dict | None:
    if e.nome == "DA BAHIA":
        return {"bairro": "Centro", "regional": "Hipercentro", "utm": [1, 2], "ponto": "endereco"}
    if e.bairro == "São Geraldo":
        return {"bairro": "São Geraldo", "regional": "Leste", "utm": [3, 4], "ponto": "bairro"}
    return None


def test_montar_guarda_o_que_foi_feito_a_mao():
    existentes = [
        {"nome": "Museu Inimá de Paula", "sigla": "IP", "endereco": "Rua da Bahia, 1201"},
        {"nome": "Casa Velha", "utm": [9, 9], "ponto": "mao", "bairro": "Lourdes"},
        {"nome": "Diversos Teatros", "fora_do_mapa": "não é um lugar"},
    ]
    da_agenda = {
        "Museu Inimá de Paula": "Rua da Bahia, 999",
        "Club 415": "Rua Star, 415 - Jardim Canadá, Nova Lima",
        "Praça Santuário São Geraldo": None,
        "Diversos Teatros": None,
    }
    casas = mapa_casas.montar(existentes, da_agenda, achar_falso, [])
    por_nome = {c["nome"]: c for c in casas}
    assert [c["nome"] for c in casas] == [
        "Casa Velha",
        "Club 415",
        "Diversos Teatros",
        "Museu Inimá de Paula",
        "Praça Santuário São Geraldo",
    ]
    inima = por_nome["Museu Inimá de Paula"]
    assert inima["endereco"] == "Rua da Bahia, 1201"
    assert (inima["sigla"], inima["utm"], inima["regional"]) == ("IP", [1, 2], "Hipercentro")
    assert por_nome["Casa Velha"] == existentes[1]
    assert por_nome["Club 415"]["fora_do_mapa"] == "Nova Lima"
    assert "utm" not in por_nome["Diversos Teatros"]
    assert "utm" not in por_nome["Praça Santuário São Geraldo"]


def test_bairro_dado_a_mao_vira_o_meio_do_bairro():
    casa = {"nome": "Praça Santuário São Geraldo", "bairro": "São Geraldo"}
    completa = mapa_casas.completar(casa, achar_falso, [])
    assert completa["ponto"] == "bairro"
    assert completa["regional"] == "Leste"


def test_gravar_e_ler_de_volta(tmp_path):
    caminho = tmp_path / "casas.yaml"
    casas = [{"nome": "CCBB", "sigla": "BB", "utm": [611000.5, 7795000.1], "ponto": "endereco"}]
    mapa_casas.gravar(casas, caminho)
    texto = caminho.read_text(encoding="utf-8")
    assert texto.startswith("# As casas da agenda")
    assert "utm: [611000.5, 7795000.1]" in texto
    assert mapa_casas.ler(caminho) == casas


def test_o_arquivo_das_casas_esta_em_ordem():
    casas = mapa_casas.ler()
    assert casas, "docs/casas.yaml sumiu"
    assert casas == sorted(casas, key=lambda c: mapa_casas.sem_acento(c["nome"]).lower())
    for c in casas:
        assert set(c) <= set(mapa_casas.ORDEM), c["nome"]
        assert c.get("utm") or c.get("fora_do_mapa"), f"{c['nome']} sem ponto"
        assert c.get("ponto") in {None, "endereco", "vizinho", "logradouro", "equipamento",
                                  "bairro", "mao"}  # fmt: skip
    siglas = [c["sigla"] for c in casas if c.get("sigla")]
    assert len(siglas) == len(set(siglas)), "sigla repetida"


@pytest.mark.parametrize(
    ("local", "esperado"),
    [
        ("Sesc Palladium – Rua Rio de Janeiro, 1046 – Centro", "Rua Rio de Janeiro, 1046 – Centro"),
        ("Museu Inimá de Paula\nRua da Bahia, 1201 - Centro", "Rua da Bahia, 1201 - Centro"),
        ("Sala Minas Gerais: Rua Tenente Brito Melo, 1090", "Rua Tenente Brito Melo, 1090"),
        ("Cine Santa Tereza", None),
        ("", None),
    ],
)
def test_endereco_do_evento(local, esperado):
    assert cultura.endereco(local) == esperado
