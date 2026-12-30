import json

import pytest

from pipeline import bacias, rios
from pipeline.exportar import preparar_noticia


def citados(titulo, linha_fina=None, lugar="bh", tema=None):
    return rios.da_noticia(titulo, linha_fina, lugar, tema)


@pytest.mark.parametrize(
    ("titulo", "linha_fina", "esperado"),
    [
        ("Parque linear pode reintegrar a cidade com o Ribeirão Arrudas", None, ["arrudas"]),
        ("Criação de parque linear", "a criação do Parque Linear Arrudas, na Avenida", ["arrudas"]),
        ("Homem joga entulhos no ribeirão do Onça e é multado", None, ["onca"]),
        ("Ribeirão da Onça ganha parque", None, ["onca"]),
        ("PBH abre licitação para ampliar Reservatório Vilarinho I", None, ["vilarinho"]),
        ("Avenida Tereza Cristina está sob alerta de inundação", None, ["arrudas"]),
        ("Obra no córrego do Leitão e no Ribeirão Arrudas", None, ["leitao", "arrudas"]),
        ("Lagoa da Pampulha terá novo tratamento de esgoto", None, ["lagoa-da-pampulha"]),
    ],
)
def test_acha_o_rio_citado(titulo, linha_fina, esperado):
    assert citados(titulo, linha_fina) == esperado


@pytest.mark.parametrize(
    ("titulo", "linha_fina"),
    [
        ("Prefeitura de Ribeirão das Neves abre concurso", None),
        ("Obras da trincheira da Cristiano Machado com a Vilarinho", None),
        ("Transposição do Rio São Francisco completa anos", None),
        ("Senadora Tereza Cristina fala de enchente", None),
        ("Virada da Pampulha terá shows", "espetáculo de águas e fogos na Lagoa da Pampulha"),
        ("Calor dobra vendas na Lagoa da Pampulha", None),
        ("Vídeo: bombeiros resgatam homem que caiu no Ribeirão Arrudas", None),
        ("CBH Rio das Velhas abre processo seletivo", None),
        ("Moradores do bairro Serra pedem praça", None),
        ("Temporal: córrego transborda e alaga bairros do Barreiro", None),
        ("Auxílio aos atingidos pela barragem da Mina Córrego do Feijão", None),
    ],
)
def test_nao_acende_o_que_nao_e_rio_de_bh(titulo, linha_fina):
    assert citados(titulo, linha_fina) == []


def test_das_ocorrencias_so_as_cheias():
    """O classificador põe temporal e corpo encontrado no mesmo tema; aqui só o temporal conta."""
    assert citados("Ribeirão Arrudas alaga avenida", tema="ocorrencias") == ["arrudas"]
    assert citados("Suspeito é preso no Ribeirão Arrudas", tema="ocorrencias") == []


def test_fora_de_bh_so_os_nomes_inconfundiveis():
    assert citados("Ribeirão Arrudas transborda em Contagem", lugar="mg") == ["arrudas"]
    assert citados("Córrego da Serra transborda em Patos", lugar="mg") == []
    assert citados("Ribeirão Arrudas", lugar="br") == []


def test_o_mapa_tem_todo_rio_que_o_texto_acende():
    lista = json.loads(rios.RIOS.read_text(encoding="utf-8"))["rios"]
    ids = [r["id"] for r in lista]
    assert len(ids) == len(set(ids))
    assert {"arrudas", "onca", "velhas", "vilarinho", rios.LAGOA} <= set(ids)
    assert all(r["d"].startswith("M") for r in lista)


def test_junta_os_trechos_com_o_mesmo_nome():
    def trecho(nome, classe, x):
        return {
            "properties": {"NOME": nome, "CLASSIF_HIDROLOGICA": classe},
            "geometry": {"type": "LineString", "coordinates": [[x, 0], [x + 100, 100]]},
        }

    camada = {
        "features": [
            trecho("SARANDI OU DO CABRAL", "CORREGO", 0),
            trecho("SARANDI", "CORREGO", 100),
            trecho("DA ONCA", "RIBEIRAO", 200),
            trecho("DO JATOBÁ", "CORREGO", 300),
            trecho("DO JATOBA", "CORREGO", 400),
            trecho("SEM NOME", "CORREGO", 500),
            trecho("DA RUA MAGI SALOMON", "CORREGO", 600),
            trecho(None, None, 700),
        ]
    }
    lagoa = {
        "features": [
            {
                "properties": {},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[0, 0], [100, 0], [100, 100], [0, 0]]],
                },
            }
        ]
    }
    prontos = bacias.rios_com_nome(camada, lagoa, bacias.Projecao(camada["features"]))
    assert [(r["nome"], r["nomes"]) for r in prontos] == [
        ("Córrego do Jatobá", ["jatoba"]),
        ("Lagoa da Pampulha", []),
        ("Ribeirão do Onça", ["onca"]),
        ("Córrego Sarandi", ["cabral", "sarandi"]),
    ]
    assert prontos[0]["d"].count("M") == 2


def test_a_noticia_vai_para_o_site_com_os_rios():
    from datetime import UTC, datetime

    n = {
        "titulo": "Parque linear pode reintegrar BH com o Ribeirão Arrudas",
        "linha_fina": None,
        "url": "https://exemplo.org/a",
        "source_id": "cmbh_noticias",
        "publicado_em": datetime(2026, 12, 14, tzinfo=UTC),
        "instancias": ["bh"],
    }
    assert preparar_noticia(n)["rios"] == ["arrudas"]
