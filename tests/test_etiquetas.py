from datetime import UTC, datetime, timedelta

import pytest

from connectors.base import Item, RawItem
from pipeline import banco, efemeras, em_alta, epicos, etiquetas, exportar, fontes, repetidas

AGORA = datetime(2026, 12, 20, 20, tzinfo=UTC)
DIA = "https://www.nytimes.com/2026/12/20/"


def noticia(caminho, horas=1, fonte="nytimes", titulo="Title", marcas=(), nomes=()):
    return {
        "source_id": fonte, "url": DIA + caminho if fonte == "nytimes" else caminho,
        "titulo": titulo, "linha_fina": None, "publicado_em": AGORA - timedelta(hours=horas),
        "instancias": [], "etiquetas": list(marcas), "nomes": list(nomes),
    }  # fmt: skip


@pytest.mark.parametrize(
    ("caminho", "secao"),
    [
        ("world/asia/a.html", "world"),
        ("us/politics/a.html", "us/politics"),
        ("us/a.html", "us"),
        ("business/energy-environment/a.html", "business"),
        ("briefing/a.html", None),
        ("opinion/a.html", None),
        ("video/world/asia/1/a.html", None),
    ],
)
def test_so_o_que_e_noticia(caminho, secao):
    assert etiquetas.secao(DIA + caminho) == secao


def test_transmissao_ao_vivo_e_noticia():
    assert etiquetas.secao("https://www.nytimes.com/live/2026/12/20/world/israel") == "world"


@pytest.mark.parametrize(
    ("caminho", "marcas", "destino"),
    [
        ("world/a.html", ["International Relations", "Global Warming"], ("politica", "noticias")),
        ("world/a.html", ["Floods (August 2026)", "Foreign Aid"], ("economia", "ambiente")),
        ("world/a.html", ["Ebola Virus", "Politics and Government"], ("economia", "saude")),
        # "Politics and Government" vem em quase tudo: só decide sozinha.
        ("world/a.html", ["Politics and Government", "Museums"], ("cultura", "noticias")),
        ("world/a.html", ["Politics and Government"], ("politica", "noticias")),
        ("world/a.html", ["Aviation Accidents, Safety and Disasters"], ("economia", "ocorrencias")),
        ("world/a.html", ["Luggage and Packing"], ("economia", "outros")),
        ("world/a.html", [], ("economia", "outros")),
        # A seção já diz.
        ("us/politics/a.html", ["Cancer"], ("politica", "noticias")),
        ("business/a.html", ["International Relations"], ("economia", "economia")),
        ("movies/a.html", ["Deaths (Obituaries)"], ("cultura", "noticias")),
        ("science/a.html", ["Elections", "Colleges and Universities"], ("economia", "educacao")),
    ],
)
def test_politica_separada_das_outras(caminho, marcas, destino):
    assert etiquetas.eixo_e_tema(DIA + caminho, marcas) == destino


def test_epicos_pelas_etiquetas():
    marcas = ["Budgets and Budgeting", "Politics and Government", "France", "Floods"]
    assert etiquetas.marcar_epicos(marcas, "noticias") == [
        {"epico": "saneamento_clima", "peso": 0.5, "subtemas": {"clima": 0.5}},
        {"epico": "orcamento_gestao", "peso": 1.0, "subtemas": {"financas_publicas": 1.0}},
    ]
    # Como nas outras fontes: ocorrência só ganha Saneamento e clima.
    assert [e["epico"] for e in etiquetas.marcar_epicos(marcas, "ocorrencias")] == [
        "saneamento_clima"
    ]


def test_todo_subtema_tem_etiquetas():
    assert set(etiquetas.SUBTEMAS) == {s.id for s in epicos.taxonomia().subtemas}


def test_entra_nos_assuntos_sem_ser_contada():
    titulos = ["Ucrânia negocia trégua", "Acordo na Ucrânia avança", "Ucrânia elege presidente"]
    dw = [noticia(f"https://dw.example/{i}", i + 2, "dw", t) for i, t in enumerate(titulos)]
    guerra = noticia(
        "world/europe/a.html", titulo="Ukraine Talks", marcas=["Peace Process"], nomes=["ukraine"]
    )
    clima = noticia("world/europe/b.html", marcas=["Floods"], nomes=["ukraine"])
    sem_nome = noticia("world/asia/c.html", marcas=["Elections"], nomes=["nepal"])
    radar = exportar.montar([guerra, clima, sem_nome, *dw], [], [], [], {}, [], [], [], AGORA)

    semana = radar["em_alta"]["7d"]["mundo"]
    assert semana["total"] == 3
    [ucrania] = [a for a in semana["eixos"]["politica"] if a["termo"] == "Ucrânia"]
    assert len(ucrania["noticias"]) == 3
    assert [radar["noticias"][i]["url"] for i in ucrania["do_times"]] == [guerra["url"]]
    assert all("nomes" not in n and "etiquetas" not in n for n in radar["noticias"])


def test_titulos_nao_sao_comparados():
    igual = "Parlamento do Nepal aprova nova lei de moradia popular"
    duas = [
        exportar.preparar_noticia(noticia("world/asia/a.html", 1, titulo=igual)),
        exportar.preparar_noticia(noticia("https://dw.example/1", 2, "dw", igual)),
    ]
    assert duas[0]["lugar"] == "mundo" and duas[0]["idioma"] == "en"
    assert repetidas.juntar(duas) == duas
    assert [n.indice for n in em_alta.ler(duas)[0]] == [1]


def test_no_banco_vence_em_30_dias_e_sai_so_durante_o_backup(conn, tmp_path):
    fontes.sincronizar(conn, fontes.carregar())

    def gravar(fonte, url, dias, **mais):
        quando = datetime.now(UTC) - timedelta(days=dias)
        payload = {"titulo": "T", "publicado_em": quando.isoformat(), **mais}
        item = Item(source_id=fonte, tipo="noticia", titulo="T", url=url, publicado_em=quando)
        banco.gravar(conn, [RawItem(source_id=fonte, url=url, payload=payload)], [item])

    gravar("nytimes", f"{DIA}world/nova.html", 20, etiquetas=["Floods"], nomes=["nepal"])
    gravar("nytimes", f"{DIA}world/velha.html", 31)
    gravar("nytimes", f"{DIA}briefing/boletim.html", 1)
    gravar("dw", "https://dw.example/velha", 31)

    def tudo():
        return {
            t: conn.execute(f"select to_jsonb(t) from civico.{t} t order by id").fetchall()
            for t in efemeras.TABELAS
        }

    assert banco.apagar_vencidas(conn, "nytimes", 30) == 1
    antes = tudo()
    assert len(antes["item"]) == len(antes["raw_item"]) == 3
    lidas = {n["url"]: n for n in exportar.ler(conn)["noticias"]}
    assert set(lidas) == {f"{DIA}world/nova.html", "https://dw.example/velha"}
    nova = lidas[f"{DIA}world/nova.html"]
    assert nova["tema"] == "ambiente" and nova["epicos"][0]["epico"] == "saneamento_clima"

    arquivo = tmp_path / "efemeras.json"
    assert efemeras.devolver(conn, arquivo) == 0  # o backup parou antes de guardar
    assert efemeras.guardar(conn, arquivo, ["nytimes"]) == 2
    assert [len(linhas) for linhas in tudo().values()] == [1, 1]
    efemeras.devolver(conn, arquivo)
    assert tudo() == antes
    efemeras.devolver(conn, arquivo)
    assert tudo() == antes
