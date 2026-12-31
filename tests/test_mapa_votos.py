import io
import json
import zipfile
from pathlib import Path

import pytest
from shapely import Point, box

from pipeline import mapa_votos as mv
from pipeline.composicao import Partidos

FIXTURES = Path(__file__).parent / "fixtures" / "tse_mapa"
PUBLICADO = mv.SAIDA


def _linhas(nome: str, campo: str = "CD_MUNICIPIO") -> list[dict[str, str]]:
    with open(FIXTURES / nome, "rb") as bruto:
        return list(mv.linhas_de_bh(bruto, campo))


@pytest.fixture(scope="module")
def montado():
    limite = mv.ler_limite(json.loads((FIXTURES / "limite.geojson").read_text(encoding="utf-8")))
    return mv.montar(
        _linhas("locais_2024.csv"),
        _linhas("locais_2026.csv"),
        _linhas("votos.csv"),
        _linhas("candidatos.csv", campo="SG_UE"),
        limite,
        Partidos.carregar(),
    )


def _celula(celulas: dict, local: str) -> int:
    return next(f["id"] for f in celulas["features"] if local in f["properties"]["locais"])


# Leitura


def test_le_so_bh_em_latin1_mesmo_com_o_codigo_no_meio_da_linha():
    linhas = _linhas("locais_2024.csv")
    assert {linha["CD_MUNICIPIO"] for linha in linhas} == {"41238"}
    assert linhas[0]["NM_LOCAL_VOTACAO"] == "ESCOLA ESTADUAL ARAÚJO"


def test_abre_o_csv_de_mg_dentro_do_zip():
    bruto = io.BytesIO()
    with zipfile.ZipFile(bruto, "w") as z:
        z.writestr("leiame.pdf", b"")
        z.writestr("x_2026_SP.csv", b"a")
        z.writestr("x_2026_MG.csv", b"b")
    assert mv.abrir(zipfile.ZipFile(bruto)).read() == b"b"


def test_sem_o_filtro_de_turno_os_eleitores_dobrariam():
    locais = mv.ler_locais(_linhas("locais_2024.csv"))
    assert len(locais) == 5
    assert locais[("33", "1015")].eleitores == 500
    assert sum(local.eleitores for local in locais.values()) == 1650


def test_coordenada_com_virgula_e_ausente():
    locais = mv.ler_locais(_linhas("locais_2026.csv"))
    assert locais[("33", "1031")].lat == -19.88
    assert mv.ler_locais(_linhas("locais_2024.csv"))[("33", "1031")].lat is None


def test_so_completa_a_coordenada_se_a_escola_for_a_mesma():
    def local(nome, lat):
        return mv.Local("1", "10", nome, "", lat, lat)

    em_2024 = {("1", "10"): local("ESCOLA A", None)}
    with pytest.raises(ValueError, match="resolver à mão"):
        mv.completar_coordenadas(em_2024, {("1", "10"): local("OUTRA ESCOLA", -19.9)})
    assert mv.completar_coordenadas(em_2024, {("1", "10"): local("ESCOLA A", -19.9)}) == 1
    assert em_2024[("1", "10")].lat == -19.9


# Células


def test_puxa_para_dentro_quem_caiu_fora(monkeypatch):
    limite = box(0, 0, 1000, 1000)
    fora = mv.Local("1", "1", "X", "", 0, 0)
    monkeypatch.setattr(mv, "_IDA", lambda lon, lat: (1100.0, 500.0))
    assert mv.projetar([fora], limite) == 1
    assert limite.contains(Point(fora.x, fora.y))
    assert fora.x == pytest.approx(1000 - mv.PARA_DENTRO, abs=0.1)


def test_locais_no_mesmo_ponto_viram_uma_celula_e_as_areas_cobrem_a_cidade():
    limite = box(0, 0, 1000, 1000)
    locais = [mv.Local("1", str(i), f"L{i}", "", 0, 0) for i in range(4)]
    for local, (x, y) in zip(locais, [(100, 100), (100, 100), (800, 200), (500, 900)], strict=True):
        local.x, local.y = x, y
    celulas = mv.montar_celulas(locais, limite)
    assert len(celulas) == 3
    assert [len(c.locais) for c in celulas] == [2, 1, 1]
    assert sum(c.forma.area for c in celulas) == pytest.approx(limite.area)
    for c in celulas:
        assert c.forma.contains(Point(c.x, c.y))


# A receita inteira, com a fixture


def test_resumo_da_fixture(montado):
    _, votos = montado
    r = votos["resumo"]
    assert (r["zonas"], r["secoes"], r["locais"], r["celulas"]) == (2, 6, 5, 4)
    assert (r["eleitores"], r["validos"], r["brancos"], r["nulos"]) == (1650, 780, 30, 15)
    assert r["eleitos"] == 2  # o de Contagem não entra
    assert r["mais_votados"] == [
        {"nome": "BELTRANA SOUZA", "votos": 360},
        {"nome": "FULANO DA SILVA", "votos": 260},
        {"nome": "CICRANO NOVO", "votos": 140},
    ]
    assert r["celulas_lideradas"] == {"PL": 2, "PSD": 1, "Novo": 1}
    assert r["empates"] == []
    assert r["santo_antonio"] == {"locais": 2, "eleitores": 750}
    assert r["em_2026"] == {"locais": 2, "secoes": 2, "eleitores": 700}
    assert (r["coordenadas_de_2026"], r["puxados_para_dentro"]) == (1, 1)


def test_votos_por_celula(montado):
    celulas, votos = montado
    ab, e = _celula(celulas, "COLÉGIO BETÂNIA"), _celula(celulas, "ESCOLA ESTRELA")
    assert _celula(celulas, "ESCOLA ESTADUAL ARAÚJO") == ab
    assert celulas["features"][ab]["properties"]["eleitores"] == 750
    assert votos["validos"][ab] == 350
    assert (votos["brancos"][ab], votos["nulos"][ab], votos["nulos"][e]) == (30, 10, 5)
    # O voto de legenda (22) conta para o partido, não para o candidato.
    assert dict(map(tuple, votos["partidos"]["PL"]))[ab] == 190
    fulano = votos["candidatos"]["1"]
    assert dict(map(tuple, fulano["votos"]))[ab] == 170
    assert (fulano["partido"], fulano["situacao"], fulano["genero"]) == ("PL", "eleito", "m")
    assert votos["candidatos"]["2"]["genero"] == "f"
    assert votos["candidatos"]["3"]["situacao"] == "suplente"
    assert "4" not in votos["candidatos"]  # sem voto, sem linha


def test_celulas_em_graus(montado):
    celulas, _ = montado
    for f in celulas["features"]:
        lon, lat = f["properties"]["ponto"]
        assert -43.99 <= lon <= -43.90 and -19.95 <= lat <= -19.86
        assert f["geometry"]["type"] in ("Polygon", "MultiPolygon")


def test_voto_num_local_desconhecido_para_tudo():
    linha = {
        "NR_TURNO": "1",
        "DS_CARGO": "Vereador",
        "NR_ZONA": "9",
        "NR_LOCAL_VOTACAO": "9",
        "NR_SECAO": "1",
        "NR_VOTAVEL": "95",
        "QT_VOTOS": "1",
        "SQ_CANDIDATO": "-1",
    }
    with pytest.raises(ValueError, match="não está no arquivo de locais"):
        mv.apurar([linha], {}, 0)


def test_conferir_aponta_o_que_nao_bate():
    controle = {"locais": 3, "celulas_lideradas": {"PL": 2}}
    assert mv.conferir({"locais": 3, "celulas_lideradas": {"PL": 2, "PT": 1}}, controle) == []
    assert mv.conferir({"locais": 4, "celulas_lideradas": {"PL": 1}}, controle) == [
        "locais: esperado 3, achado 4",
        "celulas_lideradas: esperado {'PL': 2}, achado {'PL': 1}",
    ]


# Os números de controle (seção 5.3 do dossiê), na saída publicada


@pytest.fixture(scope="module")
def publicado():
    votos = json.loads((PUBLICADO / "votos.json").read_text(encoding="utf-8"))
    celulas = json.loads((PUBLICADO / "celulas.geojson").read_text(encoding="utf-8"))
    return celulas, votos


def test_numeros_de_controle(publicado):
    _, votos = publicado
    assert mv.conferir(votos["resumo"]) == []
    assert votos["resumo"]["fatia_mediana_do_lider"] == 17.8
    # O PL 169 do controle conta uma célula empatada com o PSD (209 a 209).
    assert votos["resumo"]["empates"] == [{"celula": 81, "partidos": ["PL", "PSD"]}]


def test_saida_publicada_fecha_com_o_resumo(publicado):
    celulas, votos = publicado
    r = votos["resumo"]
    n = r["celulas"]
    assert [f["id"] for f in celulas["features"]] == list(range(n))
    assert sum(f["properties"]["eleitores"] for f in celulas["features"]) == r["eleitores"]
    assert len(votos["validos"]) == len(votos["brancos"]) == len(votos["nulos"]) == n
    assert sum(votos["validos"]) == r["validos"]
    assert sum(q for pares in votos["partidos"].values() for _, q in pares) == r["validos"]
    pablo = max(votos["candidatos"].values(), key=lambda c: sum(q for _, q in c["votos"]))
    assert (pablo["nome"], pablo["partido"]) == ("PABLO ALMEIDA", "PL")
    eleitos = [c for c in votos["candidatos"].values() if c["situacao"] == "eleito"]
    assert len(eleitos) == r["eleitos"]
