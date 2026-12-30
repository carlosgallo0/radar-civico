import json
from datetime import date

import pytest

from connectors.base import Item, RawItem
from pipeline import banco, cultura, fontes, regioes
from pipeline.regioes import BH, Territorio


def onde(local, titulo="", casa=None):
    return [
        (t.regiao or t.municipio, t.bairro)
        for t in regioes.territorios({"local": local, "titulo": titulo}, casa)
    ]


@pytest.mark.parametrize(
    ("local", "esperado"),
    [
        ("Arena Hall - Avenida Nossa Senhora do Carmo, 230 - Savassi", ("centro-sul", "Savassi")),
        ("Cine Theatro Brasil – Avenida Amazonas, 315 – Centro", ("hipercentro", "Centro")),
        ("Rua W-3, 500 - Pongelupe, Belo Horizonte", ("barreiro", "Pongelupe")),
        ("Rua José Pascoal da Silva, 20 - Letícia", ("venda-nova", "Letícia")),
        ("Parque Guilherme Lage\nRua Angola, 665 - Bairro São Paulo", ("nordeste", "São Paulo")),
        # Nome de rua não é bairro: João Pinheiro fica na Noroeste.
        ("Ponto CDL: Avenida João Pinheiro, 495 - Boa Viagem", ("centro-sul", "Boa Viagem")),
        ("Monka - Rua Nossa Senhora de Lourdes, 111 - Olhos D’Água", ("oeste", "Olhos d'Água")),
        # Só a casa, sem endereço.
        ("Museu da Moda - MUMO", ("hipercentro", "Centro")),
        # Bairro dividido: a casa diz de que lado está.
        ("Sesiminas – Rua Padre Marinho, 60 – Santa Efigênia", ("centro-sul", "Santa Efigênia")),
        # O Palácio fica no Centro, mas fora do Hipercentro da Prefeitura.
        ("Palácio das Artes\nAv. Afonso Pena,1537 - Centro", ("centro-sul", "Centro")),
        ("Avenida Coronel Oscar Paschoal, s/n - Pampulha", ("pampulha", None)),
        ("Praça de Esportes - Rua Mário Machado, 5 - Centro, Sabará", ("Sabará", "Centro")),
        ("Avenida Toronto, 200 - Jardim Canadá - Nova Lima MG", ("Nova Lima", "Jardim Canadá")),
    ],
)  # fmt: skip
def test_pelo_endereco(local, esperado):
    assert onde(local) == [esperado]


@pytest.mark.parametrize("local", ["", "Diversos Teatros", "Redes sociais e YouTube"])
def test_sem_lugar_fica_vazio(local):
    assert onde(local) == []


def test_varios_lugares():
    assert onde("Funarte - Rua Januária, 68 - Centro\nRua Silvianópolis, 74 - Santa Tereza") == [
        ("hipercentro", "Centro"),
        ("leste", "Santa Tereza"),
    ]


def test_o_titulo_diz_quando_o_local_nao_diz():
    assert onde("", "Programação de Dezembro - Centro Cultural Urucuia") == [
        ("barreiro", "Pongelupe")
    ]


def test_o_ponto_no_mapa_vale_mais():
    # Praça Domingos Gatti, no Barreiro, e a Praça da Liberdade.
    [t] = regioes.territorios({"ponto": [603125, 7790763], "bairro": "Barreiro", "local": "x"})
    assert t == Territorio(BH, "barreiro", "Barreiro")
    assert regioes.regiao_do_ponto((611086, 7795778)) == "centro-sul"
    assert regioes.regiao_do_ponto((0, 0)) is None


def test_campos_do_site():
    evento = {
        "titulo": "Samba",
        "descricao": None,
        "inicio": "2026-12-31",
        "fim": "2026-12-31",
        "hora": None,
        "local": "Rua José Pascoal da Silva, 20 - Letícia",
        "formato": "show",
        "tipo": "musica",
        "gratis": False,
    }
    linha = {"url": "https://x", "payload": evento, "sumiu": False}
    [e] = cultura.preparar_eventos([linha], date(2026, 12, 30))
    assert (e["regioes"], e["bairro"], e["municipio"]) == (["venda-nova"], "Letícia", None)
    fora = regioes.para_o_site([Territorio("Nova Lima", None, "Jardim Canadá")])
    assert fora == {"regioes": ["entorno"], "bairro": "Jardim Canadá", "municipio": "Nova Lima"}


def test_a_base_e_as_casas_combinam():
    base = json.loads(regioes.BASE.read_text("utf-8"))
    assert base["regioes"].keys() == regioes.REGIOES.keys()
    assert {b["regiao"] for b in base["bairros"].values()} <= regioes.REGIOES.keys()
    nomes = {b["nome"] for b in base["bairros"].values()}
    casas = [t for _, [t] in regioes.ler_casas()]
    assert {t.bairro for t in casas if t.bairro and t.municipio == BH} <= nomes
    assert set(regioes.APELIDOS.values()) <= base["bairros"].keys()


def test_as_casas_ligadas_direto_tem_regiao():
    from connectors.casas import CASAS

    for casa in [c["local"] for c in CASAS.values()] + ["Cine Santa Tereza", "Palácio das Artes"]:
        assert onde(casa), casa


def _quadrado(nome, x, **mais):
    anel = [[x, 0], [x + 100, 0], [x + 100, 100], [x, 100], [x, 0]]
    return {
        "properties": {"NOME": nome, **mais},
        "geometry": {"type": "Polygon", "coordinates": [anel]},
    }


def test_montar_divide_o_bairro_entre_regioes():
    ids = list(regioes.REGIOES.values())
    camada = [_quadrado(n.upper(), 100 * i) for i, n in enumerate(ids)]
    bairros = [_quadrado("Inteiro", 0), _quadrado("Dividido", 130)]
    pessoas = [_quadrado(n.upper(), 0, POPULACAO=10) for n in ids] * 2
    dados = regioes.montar(
        *({"features": f} for f in (camada, bairros, pessoas)), lido_em="2026-12-30"
    )
    assert dados["bairros"]["inteiro"] == {"nome": "Inteiro", "regiao": "barreiro"}
    assert dados["bairros"]["dividido"]["dividido"] == ["centro-sul", "hipercentro"]
    assert dados["regioes"]["norte"]["moradores"] == 20


def test_relatorio():
    texto = regioes.relatorio([{"regioes": ["norte"]}, {"regioes": []}, {"regioes": ["entorno"]}])
    assert "| Norte | 1 | 0,5 |" in texto
    assert "| Fora de BH | 1 |" in texto
    assert "| Sem lugar definido | 1 |" in texto


def test_sincronizar_grava_e_corrige(conn):
    fontes.sincronizar(conn, fontes.carregar())

    def gravar(local):
        payload = {"titulo": "Samba", "local": local}
        raw = RawItem(source_id="agenda_bh", url="https://x/a", payload=payload)
        item = Item(source_id="agenda_bh", tipo="evento", titulo="Samba", url=raw.url)
        banco.gravar(conn, [raw], [item])

    def linhas():
        return conn.execute(
            "select municipio, regional, bairro from civico.item_territorio order by id"
        ).fetchall()

    gravar("Rua X, 1 - Letícia")
    assert regioes.sincronizar(conn) == 1
    assert linhas() == [(BH, "Venda Nova", "Letícia")]
    assert regioes.sincronizar(conn) == 0
    gravar("Rua X, 1 - Buritis\nRua Y, 2 - Pampulha")
    assert regioes.sincronizar(conn) == 1
    assert linhas() == [(BH, "Oeste", "Buritis"), (BH, "Pampulha", None)]
    gravar("A definir")
    assert regioes.sincronizar(conn) == 1
    assert linhas() == []
