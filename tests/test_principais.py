from datetime import UTC, datetime, timedelta

from connectors.base import Item, RawItem
from pipeline import banco, classificar, em_alta, exportar, fontes, principais, repetidas

AGORA = datetime(2026, 12, 20, 20, tzinfo=UTC)  # 17h em Brasília


def noticia(caminho, horas=1, fonte="nytimes", titulo="Title", linha_fina=None):
    url = f"https://www.nytimes.com/2026/12/20/{caminho}" if fonte == "nytimes" else caminho
    return {
        "source_id": fonte, "url": url, "titulo": titulo, "linha_fina": linha_fina,
        "publicado_em": AGORA - timedelta(hours=horas), "instancias": [],
    }  # fmt: skip


def ficam(noticias, detalhes=None):
    por_url = {f"https://www.nytimes.com/2026/12/20/{k}": v for k, v in (detalhes or {}).items()}
    escolhidas = principais.escolher(noticias, por_url, AGORA)
    return [n["url"].removeprefix("https://www.nytimes.com/2026/12/20/") for n in escolhidas]


def test_so_as_secoes_de_noticia():
    assert ficam(
        [
            noticia("world/asia/a.html"),
            noticia("us/politics/b.html"),
            noticia("briefing/c.html"),
            noticia("movies/d.html"),
            noticia("world/canada/e.html"),
            noticia("world/canada/f.html"),
        ],
        {"world/canada/f.html": {"na_capa": True, "nomes": []}},
    ) == ["world/asia/a.html", "us/politics/b.html", "world/canada/f.html"]
    video = {**noticia("x"), "url": "https://www.nytimes.com/video/world/asia/1/x.html"}
    assert principais.escolher([video], {}, AGORA) == []


def test_no_maximo_duas_por_regiao_e_oito_por_dia():
    regioes = ["asia", "africa", "europe", "americas", "middleeast"]
    todas = [noticia(f"world/{r}/{i}.html", horas=1 + i) for r in regioes for i in range(3)]
    escolhidas = ficam(todas)
    assert len(escolhidas) == 8
    assert not [u for u in escolhidas if u.endswith("2.html")]
    # A véspera tem a conta dela.
    ontem = [noticia(f"world/{r}/ontem.html", horas=20) for r in regioes]
    assert len(ficam(todas + ontem)) == 13


def test_capa_e_assunto_de_outra_fonte_passam_na_frente():
    recentes = [noticia("world/europe/1.html", 1), noticia("world/europe/2.html", 2)]
    capa = noticia("world/europe/capa.html", 5)
    coberta = noticia("world/europe/israel.html", 6)
    dw = noticia(
        "https://dw.example/1", 9, "dw", "Premiê de Israel promete não ceder", "Netanyahu chamou."
    )
    detalhes = {
        "world/europe/capa.html": {"na_capa": True, "nomes": []},
        "world/europe/israel.html": {"na_capa": False, "nomes": ["israel", "netanyahu", "trump"]},
    }
    assert ficam([*recentes, capa, coberta, dw], detalhes) == [
        "world/europe/capa.html", "world/europe/israel.html", "https://dw.example/1",
    ]  # fmt: skip


def test_um_nome_so_ou_comum_demais_nao_e_coincidencia():
    outras = [(AGORA, "trump fala da franca")]
    assert not principais.em_outra_fonte({"france"}, AGORA, outras)
    assert principais.em_outra_fonte({"france", "lecornu"}, AGORA, [(AGORA, "lecornu na franca")])
    longe = [(AGORA - timedelta(hours=49), "lecornu na franca")]
    assert not principais.em_outra_fonte({"france", "lecornu"}, AGORA, longe)


def test_uma_por_assunto():
    nomes = ["eisenkot", "israel", "netanyahu"]
    detalhes = {f"world/middleeast/{i}.html": {"na_capa": i == 2, "nomes": nomes} for i in (1, 2)}
    noticias = [noticia("world/middleeast/1.html", 1), noticia("world/middleeast/2.html", 2)]
    assert ficam(noticias, detalhes) == ["world/middleeast/2.html"]


def test_vence_em_48_horas_e_nao_mexe_nas_outras_fontes():
    velha_de_outra = noticia("https://dw.example/1", 24 * 30, "dw")
    assert ficam([noticia("world/asia/a.html", 49), velha_de_outra]) == ["https://dw.example/1"]


def test_fora_de_toda_contagem():
    """Os termos não permitem mineração: nem Em alta, nem repetidas, nem épicos."""
    igual = "Parlamento do Nepal aprova nova lei de moradia popular"
    duas = [
        exportar.preparar_noticia(noticia("world/asia/a.html", 1, titulo=igual)),
        exportar.preparar_noticia(noticia("https://dw.example/1", 2, "dw", igual)),
    ]
    assert duas[0]["epicos"] == [] and duas[0]["lugar"] == "mundo" and duas[0]["idioma"] == "en"
    assert classificar.eixo_e_tema(noticia("world/asia/a.html")) == ("politica", "noticias")
    assert repetidas.juntar(duas) == duas
    lidas, _ = em_alta.ler(duas)
    assert [n.indice for n in lidas] == [1]  # a posição na lista continua a de antes


def test_banco_apaga_o_vencido_e_tudo_antes_do_backup(conn):
    fontes.sincronizar(conn, fontes.carregar())

    def gravar(fonte, url, horas, **mais):
        quando = datetime.now(UTC) - timedelta(hours=horas)
        payload = {"titulo": "T", "publicado_em": quando.isoformat(), **mais}
        item = Item(source_id=fonte, tipo="noticia", titulo="T", url=url, publicado_em=quando)
        banco.gravar(conn, [RawItem(source_id=fonte, url=url, payload=payload)], [item])

    asia = "https://www.nytimes.com/2026/12/20/world/asia/"
    gravar("nytimes", f"{asia}nova.html", 1, na_capa=True, nomes=["nepal"])
    gravar("nytimes", f"{asia}nova.html", 1, na_capa=False, nomes=["nepal"])
    gravar("nytimes", f"{asia}velha.html", 49, na_capa=False, nomes=[])
    gravar("dw", "https://dw.example/velha", 49)

    def quantos(tabela, fonte="nytimes"):
        consulta = f"select count(*) from civico.{tabela} where source_id = %s"
        return conn.execute(consulta, (fonte,)).fetchone()[0]

    noticias = exportar.ler(conn)["noticias"]
    assert {n["url"] for n in noticias} == {f"{asia}nova.html", "https://dw.example/velha"}

    assert banco.apagar_vencidas(conn, "nytimes", 48) == 1
    assert (quantos("item"), quantos("raw_item")) == (1, 2)
    assert banco.apagar_vencidas(conn, "nytimes", 0) == 1
    assert (quantos("item"), quantos("raw_item")) == (0, 0)
    assert (quantos("item", "dw"), quantos("raw_item", "dw")) == (1, 1)
