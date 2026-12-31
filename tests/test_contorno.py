import json
import math

from pipeline import contorno, mapa_casas

# Um quadrado de 200 no meio do quadro, como se fosse a avenida já projetada.
QUADRADO = [(180.0, 130.0), (380.0, 130.0), (380.0, 330.0), (180.0, 330.0)]
MEIO = (280.0, 230.0)


def test_encadear_vira_os_pedacos_e_deixa_o_buraco_para_o_fim():
    partes = [
        [(0, 0), (50, 0)],
        [(100, 100), (0, 100), (0, 10)],  # termina a 10 do começo: um buraco no cadastro
        [(100, 0), (50, 0)],  # ao contrário
        [(100, 0), (100, 100)],
    ]
    anel = contorno.encadear(partes)
    assert len(anel) == 6
    passos = [math.dist(a, b) for a, b in zip(anel, anel[1:], strict=False)]
    assert max(passos) == 100  # nenhum salto pelo meio do quadrado
    assert math.dist(anel[0], anel[-1]) == 10


def test_encadear_prefere_a_ponta_que_toca_a_ponta_mais_perto_de_outro_pedaco():
    # Da ponta (10, 0) há dois pedaços a 5: o que continua a linha e uma alça; a linha principal
    # se fecha primeiro porque as pontas dela se tocam.
    partes = [[(0, 0), (10, 0)], [(10, 0), (20, 0)], [(15, 3), (16, 4)]]
    anel = contorno.encadear(partes)
    i = anel.index((10, 0))
    vizinhos = {anel[i - 1], anel[(i + 1) % len(anel)]}
    assert vizinhos == {(0, 0), (20, 0)}


def test_sem_pontas_tira_o_bico():
    com_bico = [(0, 0), (10, 0), (10, 10), (11, 30), (10.5, 10.5), (0, 10)]
    assert (11, 30) not in contorno.sem_pontas(com_bico)
    assert contorno.sem_pontas(QUADRADO) == QUADRADO


def test_dentro():
    assert contorno.dentro(MEIO, QUADRADO)
    assert not contorno.dentro((400, 230), QUADRADO)


def test_na_borda_fica_na_faixa_e_respeita_a_ordem_da_distancia():
    escala = 0.1  # 10 metros por unidade
    perto = contorno.na_borda((400, 230), QUADRADO, MEIO, escala)  # 200 m além da avenida
    longe = contorno.na_borda((900, 230), QUADRADO, MEIO, escala)  # 5 km além
    assert 380 + contorno.RESPIRO <= perto[0] < longe[0] <= contorno.LARGURA - contorno.RESPIRO
    assert perto[1] == longe[1] == 230
    assert not contorno.dentro(perto, QUADRADO)


def test_desenho_poe_cada_casa_no_lugar():
    # A avenida em metros: um quadrado de 2 km.
    partes = [[(0, 0), (2000, 0), (2000, 2000)], [(2000, 2000), (0, 2000), (0, 0)]]
    casas = [
        {"nome": "No meio", "sigla": "NM", "utm": [1000, 1000], "bairro": "Centro"},
        {"nome": "Longe", "utm": [9000, 1000]},
        {"nome": "Outra cidade", "fora_do_mapa": "Nova Lima"},
        {"nome": "Sem ponto"},
    ]
    d = contorno.desenho(partes, casas, "2026-12-30")
    por_nome = {c["nome"]: c for c in d["casas"]}
    assert set(por_nome) == {"No meio", "Longe"}
    meio = por_nome["No meio"]
    assert (meio["x"], meio["y"], meio["dentro"]) == (
        contorno.LARGURA / 2,
        contorno.ALTURA / 2,
        True,
    )
    assert (meio["sigla"], meio["bairro"]) == ("NM", "Centro")
    longe = por_nome["Longe"]
    assert not longe["dentro"]
    assert longe["x"] > max(p[0] for p in d["pontos"])
    assert d["fora"] == ["Outra cidade"]
    assert d["contorno"].startswith("M") and d["contorno"].endswith("Z")


def test_o_desenho_do_site_esta_em_dia_com_a_tabela_das_casas():
    desenho = json.loads(contorno.SAIDA.read_text(encoding="utf-8"))
    casas = mapa_casas.ler()
    no_mapa = {c["nome"]: c for c in casas if c.get("utm") and not c.get("fora_do_mapa")}
    assert {c["nome"] for c in desenho["casas"]} == set(no_mapa), (
        "docs/casas.yaml mudou: rode uv run python -m pipeline.mapa_casas"
    )
    for c in desenho["casas"]:
        assert c.get("sigla") == no_mapa[c["nome"]].get("sigla"), c["nome"]
        assert 0 <= c["x"] <= desenho["largura"] and 0 <= c["y"] <= desenho["altura"]
    assert desenho["fora"] == sorted(c["nome"] for c in casas if c.get("fora_do_mapa"))


def test_o_nome_de_cada_regional_de_fora_fica_na_faixa_na_direcao_dela():
    partes = [[(0, 0), (2000, 0), (2000, 2000)], [(2000, 2000), (0, 2000), (0, 0)]]
    quadrado = [[0, 0], [1000, 0], [1000, 1000], [0, 1000]]

    def deslocado(dx, dy):
        return {"aneis": [[[x + dx, y + dy] for x, y in quadrado]]}

    regioes = {
        "pampulha": deslocado(-2000, 6000),  # ao norte e um pouco a oeste
        "venda-nova": deslocado(500, 9000),
        "barreiro": deslocado(-8000, -6000),  # a sudoeste
        "centro-sul": deslocado(500, 500),  # a da avenida não ganha nome
    }
    d = contorno.desenho(partes, [], "2026-12-30", regioes)
    nomes = {r["nome"]: r for r in d["regioes"]}
    assert set(nomes) == {"Barreiro", "Pampulha", "Venda Nova"}
    meio_x, meio_y = d["centro"]
    assert nomes["Pampulha"]["y"] < meio_y and nomes["Pampulha"]["x"] < meio_x
    assert nomes["Barreiro"]["y"] > meio_y and nomes["Barreiro"]["x"] < meio_x
    for r in d["regioes"]:
        assert not contorno.dentro((r["x"], r["y"]), d["pontos"])
        assert 0 < r["x"] < contorno.LARGURA and 0 < r["y"] < contorno.ALTURA
    assert contorno.desenho(partes, [], "2026-12-30")["regioes"] == []


def test_o_desenho_do_site_tem_o_endereco_e_o_nome_das_regionais_de_fora():
    desenho = json.loads(contorno.SAIDA.read_text(encoding="utf-8"))
    assert {r["nome"] for r in desenho["regioes"]} == {
        "Barreiro",
        "Leste",
        "Nordeste",
        "Noroeste",
        "Norte",
        "Oeste",
        "Pampulha",
        "Venda Nova",
    }
    assert sum(1 for c in desenho["casas"] if c.get("endereco")) > 90


def test_a_bh_inteira_cabe_no_quadro_de_norte_para_cima_e_poe_cada_casa_no_lugar():
    def quadrado(x0, y0, lado):
        return {
            "moradores": 1000,
            "aneis": [[[x0, y0], [x0 + lado, y0], [x0 + lado, y0 + lado], [x0, y0 + lado]]],
        }

    regioes = {"venda-nova": quadrado(0, 10000, 10000), "barreiro": quadrado(0, 0, 10000)}
    avenida = [(4000, 4000), (6000, 4000), (6000, 6000), (4000, 6000)]
    casas = [
        {"nome": "No meio", "utm": [5000, 5000]},
        {"nome": "Ao norte", "utm": [5000, 15000]},
        {"nome": "Sem lugar", "utm": [5000, 5000], "fora_do_mapa": True},
        {"nome": "Sem endereço"},
    ]
    c = contorno.cidade(avenida, regioes, casas)
    assert [r["nome"] for r in c["regioes"]] == ["Barreiro", "Venda Nova"]
    norte, sul = c["regioes"][1], c["regioes"][0]
    assert norte["y"] < sul["y"]  # o norte fica em cima
    for r in c["regioes"]:
        x0, y0, x1, y1 = r["caixa"]
        assert contorno.MARGEM - 0.1 <= x0 < x1 <= contorno.LARGURA - contorno.MARGEM + 0.1
        assert contorno.MARGEM - 0.1 <= y0 < y1 <= contorno.ALTURA - contorno.MARGEM + 0.1
    assert {k["nome"]: k["dentro"] for k in c["casas"]} == {"No meio": True, "Ao norte": False}
    meio = next(k for k in c["casas"] if k["nome"] == "No meio")
    assert math.dist((meio["x"], meio["y"]), c["centro"]) < 1
    assert c["metros_por_unidade"] == round(20000 / (contorno.ALTURA - 2 * contorno.MARGEM), 1)


def test_o_desenho_do_site_tem_a_bh_inteira():
    cidade = json.loads(contorno.SAIDA.read_text(encoding="utf-8"))["cidade"]
    assert len(cidade["regioes"]) == 10
    assert len(cidade["casas"]) > 90
    assert 20 < sum(c["dentro"] for c in cidade["casas"]) < len(cidade["casas"]) / 2
    for c in cidade["casas"]:
        assert 0 < c["x"] < contorno.LARGURA and 0 < c["y"] < contorno.ALTURA
