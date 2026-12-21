from datetime import UTC, date, datetime, timedelta

from connectors.base import Item, RawItem
from pipeline import banco, exportar, fontes

AGORA = datetime.now(UTC)


def lei(**mudancas):
    return {
        "sigla": "PL", "numero": "10", "ano": "2026", "ementa": "Cria um programa.",
        "resumo": None, "autores": [], "situacao": "Em análise", "temas": [],
        "data": "2026-12-04", **mudancas,
    }  # fmt: skip


def linha(fonte="almg", url="https://x.example/1", **mudancas):
    return {"fonte": fonte, "url": url, "payload": lei(**mudancas)}


def test_especie():
    especies = {
        s: exportar.preparar_lei(linha(sigla=s))["especie"] for s in ("PL", "MPV", "LEI", "DEC")
    }
    assert especies == {"PL": "projeto", "MPV": "projeto", "LEI": "lei", "DEC": "decreto"}


def test_lugar_e_casa_de_cada_fonte():
    achados = {f: exportar.preparar_lei(linha(f)) for f in exportar.CASAS_LEGISLATIVAS}
    assert {f: (x["lugar"], x["casa"]) for f, x in achados.items()} == {
        "cmbh": ("bh", None), "cmbh_plenario": ("bh", None), "almg": ("mg", None),
        "camara_deputados": ("br", "Câmara"), "senado": ("br", "Senado"),
    }  # fmt: skip
    # Uma lei já passou pelas duas casas.
    assert exportar.preparar_lei(linha("camara_deputados", sigla="LEI"))["casa"] is None


def test_autor_antigo_sem_a_marca_de_parlamentar():
    autores = [
        {"nome": "Deputada Fulana", "partido": "PXX"},
        {"nome": "Governador", "partido": None},
    ]
    preparados = exportar.preparar_lei(linha(autores=autores))["autores"]
    assert [a["parlamentar"] for a in preparados] == [True, False]


def test_tema_vem_da_casa_ou_das_palavras():
    assert exportar.preparar_lei(linha(temas=["Da casa"]))["temas"] == ["Da casa"]
    sem_tema = linha("cmbh", ementa="Cria um programa.", palavras_chave="escola, aluno")
    assert exportar.preparar_lei(sem_tema)["temas"] == ["Educação"]


def test_projeto_que_passou_pelas_duas_casas_aparece_uma_vez():
    leis = exportar.escolher_leis(
        [
            linha("senado", "https://senado.example/1", data="2026-12-01"),
            linha("camara_deputados", "https://camara.example/1", data="2026-12-09"),
            linha("almg", "https://almg.example/1"),  # mesmo número, outro lugar
        ]
    )
    assert [(x["lugar"], x["casa"]) for x in leis] == [("br", "Câmara"), ("mg", None)]


def test_projetos_nao_tiram_o_lugar_das_leis(monkeypatch):
    monkeypatch.setattr(exportar, "LEIS_POR_COLUNA", 2)
    projetos = [linha(numero=str(n), data="2026-12-09") for n in range(5)]
    leis = exportar.escolher_leis([*projetos, linha(sigla="LEI", data="2026-01-01")])
    assert [x["especie"] for x in leis] == ["projeto", "projeto", "lei"]


def test_ler_do_banco(conn):
    fontes.sincronizar(conn, fontes.carregar())

    def item(url, quando):
        return Item(
            source_id="o_fator", tipo="noticia", titulo="BH teste", url=url, publicado_em=quando
        )

    raws = [
        RawItem(source_id="almg", url="https://almg.example/1", payload=lei(situacao=situacao))
        for situacao in ("Em análise", "Arquivado")
    ]
    banco.gravar(
        conn,
        raws,
        [
            item("https://x.example/nova", AGORA - timedelta(hours=1)),
            item("https://x.example/velha", AGORA - timedelta(days=400)),
        ],
    )
    dados = exportar.ler(conn)
    assert [n["url"] for n in dados["noticias"]] == ["https://x.example/nova"]
    assert dados["noticias"][0]["eixo"] == "politica"
    assert [x["situacao"] for x in dados["leis"]] == ["Arquivado"]  # só a versão mais recente


def test_previsao_nao_mostra_o_que_passou():
    dias = [{"dia": f"2026-12-{n}"} for n in (9, 10, 11)]
    dias[0]["dia"] = "2026-12-09"
    linhas = [{"payload": {"dias": dias}}]
    assert exportar.preparar_previsao(linhas, date(2026, 12, 10)) == dias[1:]


def test_montar_sem_nada_no_banco():
    dados = exportar.montar([], [], [], [], {}, [], [], [], datetime(2026, 12, 10, 20, tzinfo=UTC))
    assert [dados[p] for p in ("noticias", "leis", "eventos", "filmes")] == [[], [], [], []]


def test_executivo_fica_fora_das_noticias():
    noticias = [
        {"source_id": fonte, "titulo": titulo, "linha_fina": None, "url": f"https://x.example/{i}",
         "publicado_em": AGORA, "instancias": ["bh"]}
        for i, (fonte, titulo) in enumerate([
            ("pbh_obras", "PBH abre licitação para obras de drenagem"),
            ("pbh_noticias", "Prefeitura paga o 13º"),
            ("o_fator", "Vereador muda de partido"),
        ])
    ]  # fmt: skip
    dados = exportar.montar(noticias, [], [], [], {}, [], [], [], AGORA)
    assert [(e["tipo"], e["etapa"]) for e in dados["executivo"]] == [
        ("obra", "Em licitação"), ("governo", None),
    ]  # fmt: skip
    assert [n["fonte"] for n in dados["noticias"]] == ["o_fator"]


def test_nobel_so_do_ultimo_ano_com_literatura_na_frente():
    def premio(ano, categoria):
        payload = {"ano": ano, "categoria": categoria, "premiados": ["Alguém"]}
        return {"url": f"https://x.example/{ano}/{categoria}", "payload": payload}

    nobel = [premio(2025, "Literatura"), premio(2026, "Física"), premio(2026, "Literatura")]
    nomes = [(p["ano"], p["categoria"]) for p in exportar.preparar_nobel(nobel)]
    assert nomes == [(2026, "Literatura"), (2026, "Física")]


def test_registro_estragado_nao_derruba_o_site():
    boa = {"source_id": "o_fator", "titulo": "BH", "linha_fina": None, "url": "https://x.example/a",
           "publicado_em": AGORA, "instancias": ["bh"]}  # fmt: skip
    estragada = {**boa, "titulo": None}
    vazio = [{"url": "https://x.example/b", "payload": {}, "fonte": "almg", "sumiu": False}]
    leis = [*vazio, linha(url="https://x.example/lei")]
    dados = exportar.montar(
        [estragada, boa], leis, vazio, vazio, {"Cinema": vazio}, vazio, vazio, [], AGORA,
        vazio, vazio,
    )  # fmt: skip
    assert [n["url"] for n in dados["noticias"]] == ["https://x.example/a"]
    assert [x["url"] for x in dados["leis"]] == ["https://x.example/lei"]
    partes = ("eventos", "filmes", "previsao", "nobel")
    assert [dados[p] for p in partes] == [[], [], [], []]


def test_dia_em_que_o_evento_comecou_sobrevive_no_banco(conn, monkeypatch):
    # Só o que está no banco: o cadastro à mão de verdade mudaria a conta.
    monkeypatch.setattr(exportar.cultura, "ler_a_mao", lambda: [])
    fontes.sincronizar(conn, fontes.carregar())
    url = "https://portalbelohorizonte.example/peca"
    base = {"titulo": "Peça", "descricao": None, "fim": "2999-12-31", "hora": None, "local": "CCBB",
            "formato": "teatro", "tipo": "", "gratis": False}  # fmt: skip
    for inicio in ("2026-01-01", None):
        raw = RawItem(source_id="agenda_bh", url=url, payload={**base, "inicio": inicio})
        banco.gravar(conn, [raw], [])
    [e] = exportar.ler(conn)["eventos"]
    assert (e["inicio"], e["secao"]) == ("2026-01-01", "cartaz")


def test_diario_oficial_entra_no_executivo():
    def ato(i, data, resumo):
        payload = {
            "categoria": "Decreto", "numero": f"DECRETO Nº {i}", "resumo": resumo,
            "orgao": "GP", "orgao_nome": "Gabinete do Prefeito", "data": data, "edicao": 1,
        }  # fmt: skip
        return {"url": f"https://dom-web.pbh.gov.br/visualizacao/ato/{i}", "payload": payload}

    diario = [ato(1, "2026-12-14", "Altera o decreto."), ato(2, "2026-12-15", None), {"url": "x"}]
    dados = exportar.montar([], [], [], [], {}, [], [], [], AGORA, diario=diario)
    assert [(e["tipo"], e["titulo"], e["categoria"]) for e in dados["executivo"]] == [
        ("diario", "DECRETO Nº 2", "Decreto"),  # sem ementa, fica o número; o mais novo antes
        ("diario", "Altera o decreto.", "Decreto"),
    ]


def test_painel_ignora_o_registro_estragado():
    boa = {
        "url": "https://x.example/#roubos",
        "payload": {"indicador": "roubos", "ate": "2026-11", "meses": {"2025": [1] * 12}},
    }
    estragada = {"url": "https://x.example/#assassinatos", "payload": {"indicador": "assassinatos"}}
    dados = exportar.montar([], [], [], [], {}, [], [], [], AGORA, do_painel=[boa, estragada])
    assert set(dados["painel"]) == {"roubos"}
    assert dados["painel"]["roubos"]["total"] == 12
