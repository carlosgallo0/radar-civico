import json
import math
from pathlib import Path

from pipeline import contorno, referencias

FIXTURE = Path(__file__).parent / "fixtures" / "bhmap_referencias.json"


def camadas():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_nome_da_estacao_volta_com_acento_e_preposicao_minuscula():
    assert referencias.nome_da_estacao("SANTA  INES") == "Santa Inês"
    assert referencias.nome_da_estacao("PRIMEIRO DE MAIO") == "Primeiro de Maio"
    assert referencias.nome_da_estacao("SAO GABRIEL") == "São Gabriel"


def test_emendar_junta_os_pedacos_que_se_tocam_em_qualquer_sentido():
    partes = [[(2, 0), (3, 0)], [(0, 0), (1, 0)], [(2, 0), (1, 0)], [(9, 9), (10, 9)]]
    linhas = referencias.emendar(partes)
    assert sorted(len(linha) for linha in linhas) == [2, 4]
    longa = max(linhas, key=len)
    assert {longa[0], longa[-1]} == {(0, 0), (3, 0)}


def test_em_ordem_vai_de_uma_ponta_a_outra():
    estacoes = [{"nome": n, "utm": (x, 0)} for n, x in [("c", 2), ("a", 0), ("d", 3), ("b", 1)]]
    nomes = "".join(e["nome"] for e in referencias.em_ordem(estacoes))
    assert nomes in ("abcd", "dcba")


def test_ler_acha_os_lugares_o_metro_as_avenidas_e_a_lagoa():
    refs = referencias.ler(camadas())
    nomes = {p["nome"]: p for p in refs["pontos"]}
    for nome in ("Praça Sete", "Praça da Liberdade", "Praça da Estação", "Mercado Central"):
        assert nomes[nome]["tipo"] in ("praca", "lugar")
    assert nomes["Mineirão"]["tipo"] == "lugar"
    estacoes = [p["nome"] for p in refs["pontos"] if p["tipo"] == "metro"]
    assert len(estacoes) == 18 and estacoes[0] in ("Vilarinho", "Cidade Industrial")
    # A Praça Sete é o cruzamento da Afonso Pena com a Amazonas.
    sete = nomes["Praça Sete"]["utm"]
    linhas = {linha["nome"]: linha for linha in refs["linhas"]}
    for avenida in ("Av. Afonso Pena", "Av. Amazonas"):
        pontos = [p for parte in linhas[avenida]["partes"] for p in parte]
        assert referencias.distancia_ao_traco(sete, pontos) < 60
    # O trilho longe da Linha 1 fica de fora.
    assert len(linhas["Metrô"]["partes"]) >= 1
    trilho = [p for parte in linhas["Metrô"]["partes"] for p in parte]
    entre = [p["utm"] for p in refs["pontos"] if p["tipo"] == "metro"]
    assert all(
        referencias.distancia_ao_traco(p, entre) < referencias.PERTO_DO_TRILHO for p in trilho
    )
    assert referencias.area(refs["lagoa"]) > 1_000_000


def test_no_contorno_so_fica_o_que_esta_dentro_da_avenida():
    refs = referencias.ler(camadas())
    # Um quadrado de 4 km em volta da Praça Sete faz as vezes da avenida.
    sx, sy = next(p["utm"] for p in refs["pontos"] if p["nome"] == "Praça Sete")
    lado = 2000

    def proj(p):
        return ((p[0] - sx + lado) / 10, (sy + lado - p[1]) / 10)

    anel = [(0, 0), (400, 0), (400, 400), (0, 400)]
    quadro = referencias.no_quadro(refs, proj, 0.6, anel)
    nomes = {p["nome"] for p in quadro["pontos"]}
    assert {"Praça Sete", "Mercado Central"} <= nomes
    assert "Mineirão" not in nomes and "Vilarinho" not in nomes
    assert quadro["lagoa"] is None
    for linha in quadro["linhas"]:
        numeros = [float(v) for v in linha["caminho"].replace("M", " ").split()]
        assert all(-0.1 <= v <= 400.1 for v in numeros)
    afonso = next(linha for linha in quadro["linhas"] if linha["nome"] == "Av. Afonso Pena")
    x, y, angulo = afonso["lugares"][0]
    assert -90 <= angulo <= 90 and 0 < x < 400 and 0 < y < 400


def test_na_cidade_vai_tudo_e_a_lagoa_ganha_nome():
    refs = referencias.ler(camadas())
    quadro = referencias.no_quadro(refs, lambda p: (p[0] / 100, p[1] / 100), 0.5)
    assert len(quadro["pontos"]) == len(refs["pontos"])
    assert quadro["lagoa"]["nome"] == "Lagoa da Pampulha"


def test_recortar_corta_a_linha_na_borda():
    trechos = referencias.recortar([(-5, 5), (15, 5)], lambda p: 0 <= p[0] <= 10)
    assert len(trechos) == 1
    assert math.isclose(trechos[0][0][0], 0) and math.isclose(trechos[0][-1][0], 10)


def test_o_desenho_do_site_tem_os_pontos_de_referencia():
    desenho = json.loads(contorno.SAIDA.read_text(encoding="utf-8"))
    no_contorno = {p["nome"] for p in desenho["referencias"]["pontos"]}
    assert {"Praça Sete", "Praça da Liberdade", "Mercado Central", "Rodoviária"} <= no_contorno
    assert {linha["nome"] for linha in desenho["referencias"]["linhas"]} >= {
        "Av. Afonso Pena",
        "Av. Amazonas",
    }
    cidade = desenho["cidade"]["referencias"]
    assert "Mineirão" in {p["nome"] for p in cidade["pontos"]}
    assert sum(p["tipo"] == "metro" for p in cidade["pontos"]) == 18
    assert cidade["lagoa"]


def test_ler_traz_o_meio_de_cada_bairro_e_a_cidade_os_poe_no_quadro():
    refs = referencias.ler(camadas())
    nomes = [b["nome"] for b in refs["bairros"]]
    assert nomes == ["Santa Tereza", "Savassi"]
    savassi = refs["bairros"][1]["utm"]
    sete = next(p["utm"] for p in refs["pontos"] if p["nome"] == "Praça Sete")
    # A Savassi fica a uns 1,5 km da Praça Sete, para o sul.
    assert 800 < math.dist(savassi, sete) < 2500 and savassi[1] < sete[1]
    quadro = referencias.no_quadro(refs, lambda p: (p[0] / 100, p[1] / 100), 0.5)
    assert [b[0] for b in quadro["bairros"]] == nomes
    no_contorno = referencias.no_quadro(refs, lambda p: (0, 0), 0.5, [(0, 0), (1, 0), (1, 1)])
    assert no_contorno["bairros"] == []


def test_a_projecao_do_site_poe_cada_casa_no_lugar_dela():
    desenho = json.loads(contorno.SAIDA.read_text(encoding="utf-8"))
    cidade = desenho["cidade"]
    (mx, my), escala = cidade["projecao"]["meio"], cidade["projecao"]["escala"]
    assert math.isclose(1 / escala, cidade["metros_por_unidade"], rel_tol=0.01)
    assert len(cidade["referencias"]["bairros"]) > 450
    from pipeline import mapa_casas

    utm = {c["nome"]: c["utm"] for c in mapa_casas.ler() if c.get("utm")}
    for c in cidade["casas"][:20]:
        e, n = utm[c["nome"]]
        x = desenho["largura"] / 2 + (e - mx) * escala
        y = desenho["altura"] / 2 - (n - my) * escala
        assert math.dist((x, y), (c["x"], c["y"])) < 0.2
