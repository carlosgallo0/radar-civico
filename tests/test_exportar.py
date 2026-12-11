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


def test_especie():
    especies = {
        s: exportar.preparar_lei("u", lei(sigla=s))["especie"] for s in ("PL", "LEI", "DEC")
    }
    assert especies == {"PL": "projeto", "LEI": "lei", "DEC": "decreto"}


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
    vazio = [{"url": "https://x.example/b", "payload": {}, "sumiu": False}]
    leis = [*vazio, {"url": "https://x.example/lei", "payload": lei()}]
    dados = exportar.montar(
        [estragada, boa], leis, vazio, vazio, {"Cinema": vazio}, vazio, vazio, [], AGORA,
        vazio, vazio,
    )  # fmt: skip
    assert [n["url"] for n in dados["noticias"]] == ["https://x.example/a"]
    assert [x["url"] for x in dados["leis"]] == ["https://x.example/lei"]
    partes = ("eventos", "filmes", "previsao", "nobel")
    assert [dados[p] for p in partes] == [[], [], [], []]
