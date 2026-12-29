import json
from pathlib import Path

import pytest

from pipeline import bacias

FIXTURES = Path(__file__).parent / "fixtures"


def carregar(nome: str) -> dict:
    return bacias.ler_json((FIXTURES / nome).read_bytes())


def contem(b: dict) -> bool:
    # Uma bacia tem um a mais sem rede do que fora da estação: arredondamento da Prefeitura.
    return b["sem_rede"] - 1 <= b["fora_da_estacao"] <= b["populacao"]


def test_simplificar_tira_o_ponto_quase_alinhado_e_guarda_a_curva():
    reta = [(0, 0), (5, 0.1), (10, 0)]
    assert bacias.simplificar(reta, 0.5) == [(0, 0), (10, 0)]
    curva = [(0, 0), (5, 3), (10, 0)]
    assert bacias.simplificar(curva, 0.5) == curva


def test_ler_json_aceita_latin1():
    corpo = '{"nome": "Córrego"}'.encode("latin-1")
    assert bacias.ler_json(corpo) == {"nome": "Córrego"}


def test_projecao_poe_o_norte_em_cima():
    feicoes = [{"geometry": {"type": "LineString", "coordinates": [[0, 0], [300, 600]]}}]
    proj = bacias.Projecao(feicoes, largura=30)
    assert proj.altura == 60
    assert proj((0, 600)) == (0, 0)
    assert proj((300, 0)) == (30, 60)


def feicao(tipo: str, coordenadas: list, **propriedades) -> dict:
    return {
        "geometry": {"type": tipo, "coordinates": coordenadas},
        "properties": propriedades,
    }


def quadrado(x: float, y: float, lado: float) -> list:
    return [[x, y], [x + lado, y], [x + lado, y + lado], [x, y + lado], [x, y]]


def test_area_desconta_os_buracos():
    com_buraco = feicao("MultiPolygon", [[quadrado(0, 0, 2000), quadrado(500, 500, 1000)]])
    assert bacias.area([com_buraco]) == 3.0


def test_nascentes_ficam_no_grupo_da_nota():
    proj = bacias.Projecao([feicao("Polygon", [quadrado(0, 0, 100)])], largura=100)
    nascentes = [feicao("Point", [10, 90], ID_NASCENTE=i) for i in (1, 2, 3)]
    notas = [
        feicao("Point", [10, 90], ID_NASC=1, AVALIACAO_QUALIDADE="OTIMA"),
        feicao("Point", [10, 90], ID_NASC=2, AVALIACAO_QUALIDADE="ABAIXO DO ESPERADO"),
    ]
    dados = bacias.nascentes_no_mapa(nascentes, notas, proj)
    assert dados["total"] == 3
    assert {g["nota"]: g["quantas"] for g in dados["grupos"]} == {
        "otima": 1,
        "boa": 0,
        "abaixo": 1,
        "sem_nota": 1,
    }
    assert dados["grupos"][0]["d"] == "M10 10h0"


def test_estacao_sem_fonte_nao_passa(tmp_path):
    texto = bacias.ESTACOES.read_text("utf-8").replace("fonte: Agência Minas", "fonte:")
    arquivo = tmp_path / "estacoes.yaml"
    arquivo.write_text(texto, "utf-8")
    with pytest.raises(ValueError, match="pampulha"):
        bacias.ler_estacoes(arquivo)


def test_montar_com_as_camadas_do_bhmap():
    isa = carregar("bhmap_isa_bacia.json")
    rios = carregar("bhmap_curso_dagua.json")
    x, y = isa["features"][0]["geometry"]["coordinates"][0][0][0][:2]
    camadas = {
        "isa": isa,
        "rios": rios,
        "limite": {"features": [feicao("MultiPolygon", [[quadrado(x, y, 1000)]])]},
        "inundacao": {"features": [feicao("MultiPolygon", [[quadrado(x, y, 500)]])]},
        "nascentes": {"features": [feicao("Point", [x, y], ID_NASCENTE=1)]},
        "notas": {"features": []},
    }
    dados = bacias.montar(camadas, bacias.ler_estacoes(), "2026-12-26")
    assert dados["area_km2"] == 1.0 and dados["divisa"].startswith("M")
    assert dados["inundacao"]["km2"] == 0.2

    assert dados["extraido_em"] == "2026-12-26"
    assert dados["largura"] == bacias.LARGURA and dados["altura"] > 0
    assert [b["nome"] for b in dados["bacias"]] == ["Ribeirão Arrudas", "Ribeirão Arrudas"]
    for b in dados["bacias"]:
        assert b["d"].startswith("M") and b["d"].endswith("Z")
        assert 0 <= b["isa"] <= 1
        # Quem não tem rede também fica fora da estação: um número contém o outro.
        assert contem(b)

    canais = {r["canal"]: r for r in dados["rios"]}
    assert list(canais) == ["natural", "aberto", "fechado", "sem_cadastro"]
    assert canais["natural"]["km"] > 0 and canais["natural"]["d"].startswith("M")
    assert canais["fechado"]["km"] > 0
    assert canais["sem_cadastro"] == {"canal": "sem_cadastro", "km": 0.0, "d": ""}


def test_o_json_do_site_esta_coerente():
    dados = json.loads((bacias.SAIDA).read_text("utf-8"))
    assert len(dados["bacias"]) == 98
    assert all(contem(b) for b in dados["bacias"])
    assert {r["canal"] for r in dados["rios"]} == {"natural", "aberto", "fechado", "sem_cadastro"}
    # A lista de estações mudou? Rode `python -m pipeline.bacias` para o mapa acompanhar.
    no_mapa = [{c: v for c, v in e.items() if c not in ("x", "y")} for e in dados["estacoes"]]
    lido = bacias.ler_estacoes()
    assert no_mapa == [{c: v for c, v in e.items() if c != "utm"} for e in lido["estacoes"]]
    assert dados["agua"] == lido["agua"]
    for e in dados["estacoes"]:
        assert 0 <= e["x"] <= dados["largura"] and 0 <= e["y"] <= dados["altura"]
    assert sum(g["quantas"] for g in dados["nascentes"]["grupos"]) == dados["nascentes"]["total"]
    assert 0 < dados["inundacao"]["km2"] < dados["area_km2"]
    # As bacias cabem na moldura, com folga do arredondamento. Os rios do cadastro passam um
    # pouco da divisa; o site os recorta pelas bacias.
    for b in dados["bacias"]:
        numeros = [float(n) for n in b["d"].replace("M", " ").replace("Z", " ").split()]
        assert all(-2 <= x <= dados["largura"] + 2 for x in numeros[0::2])
        assert all(-2 <= y <= dados["altura"] + 2 for y in numeros[1::2])
