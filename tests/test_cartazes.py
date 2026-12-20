import json
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from connectors.cine_santa_tereza import ler_sessoes
from pipeline import cartazes, cultura

HOJE = date(2026, 12, 11)


def achado(titulo, lancado, popularidade=1.0, original=None, cartaz="/c.jpg"):
    return {
        "title": titulo, "original_title": original or titulo, "release_date": lancado,
        "popularity": popularidade, "id": 7, "poster_path": cartaz,
    }  # fmt: skip


@pytest.mark.parametrize(
    ("titulo", "ano", "resultado", "serve"),
    [
        ("Duna - Parte Três", None, achado("Duna: Parte Três", "2026-12-18"), True),
        ("Shrek (25º Aniversário)", None, achado("Shrek", "2001-05-18"), True),
        ("Pecadora", None, achado("Pecadora", "1947-01-01"), False),
        ("Kevin e mais 1", 2021, achado("Kevin", "2021-01-29"), True),
        ("Kevin", 2021, achado("Kevin", "2011-01-29"), False),
        ("Nosferatu", 2024, achado("Nosferatu: o Vampiro", "2024-12-25"), True),
        ("Nosferatu", 2024, achado("Nosferatu: o Vampiro", "2023-12-25"), False),
        ("Um Conto de Natal - Scrooge", 2009, achado("Um Conto de Natal", "2009-05-21"), False),
        ("Nome em português", None, achado("X", "2026-11-01", original="Nome em Português"), True),
        ("Leviticus", None, achado("Leviticus", "2026-06-01", cartaz=None), False),
        ("Leviticus", None, achado("Outra coisa", "2026-06-01"), False),
        ("Leviticus", None, achado("Leviticus", ""), False),
    ],
)  # fmt: skip
def test_so_o_filme_certo(titulo, ano, resultado, serve):
    assert bool(cartazes.escolher([resultado], titulo, ano, HOJE)) == serve


def test_nome_igual_ganha_do_mais_popular():
    resultados = [
        achado("Minotauro", "2026-01-01", 1),
        achado("Minotauro: a volta", "2026-01-01", 90),
    ]
    assert cartazes.escolher(resultados, "Minotauro", None, HOJE)["title"] == "Minotauro"


class ClienteFalso:
    def __init__(self, *resultados):
        self.resultados, self.pedidos = resultados, []

    def obter(self, url, cabecalhos):
        self.pedidos.append((url, cabecalhos))
        if "/movie/7?" in url:
            ficha = {"genres": [{"name": "Drama"}], "origin_country": ["BR"]}
            return json.dumps(ficha | {"vote_average": 7.4, "vote_count": 80}).encode()
        return json.dumps({"results": self.resultados}).encode()


def radar():
    return {
        "filmes": [
            {"titulo": "Duna", "foto": None, "credito": None},
            {"titulo": "Com foto", "foto": "https://x.example/f.jpg", "credito": None},
        ],
        "eventos": [
            {"titulo": "Duna", "categoria": "cinema", "ano": None, "foto": None},
            {"titulo": "Duna", "categoria": "musica", "ano": 2026, "foto": None},
        ],
    }


def test_preenche_so_o_que_falta_e_lembra(tmp_path):
    memoria = tmp_path / "cartazes.json"
    cliente = ClienteFalso(achado("Duna", "2026-12-18"))
    for _ in range(2):
        dados = radar()
        cartazes.preencher(dados, memoria, cliente, "segredo", HOJE)
        assert dados["filmes"][0]["foto"] == cartazes.IMAGENS + "/c.jpg"
        assert dados["filmes"][0]["credito"] == cartazes.CREDITO
        assert dados["filmes"][1]["foto"] == "https://x.example/f.jpg"
        assert [e["foto"] for e in dados["eventos"]] == [None, None]
        assert (dados["filmes"][0]["generos"], dados["filmes"][0]["paises"]) == (["Drama"], ["BR"])
        assert dados["filmes"][0]["nota"] == 7.4
    assert len(cliente.pedidos) == 3  # busca e ficha de Duna, busca de "Com foto"
    url, cabecalhos = cliente.pedidos[0]
    assert cabecalhos == {"Authorization": "Bearer segredo"}
    assert "segredo" not in url and "segredo" not in memoria.read_text(encoding="utf-8")


def test_procura_por_partes_do_titulo_so_com_o_ano():
    class Exigente(ClienteFalso):
        def obter(self, url, cabecalhos):
            resposta = super().obter(url, cabecalhos)
            return resposta if "query=O+Grinch&" in url else b'{"results": []}'

    cliente = Exigente(achado("O Grinch", "2000-11-17"))
    nome = "O Grinch: especial de Natal"
    assert cartazes.buscar(nome, 2000, None, cliente, "x", HOJE)
    assert not cartazes.buscar(nome, None, None, cliente, "x", HOJE)


class Catalogo:
    """Um TMDB de mentira: cada filme responde às buscas que dizem o nome dele."""

    def __init__(self, *filmes):
        self.filmes = {i: {**f, "id": i} for i, f in enumerate(filmes, 1)}
        self.buscas = []

    def obter(self, url, cabecalhos):
        endereco = urlsplit(url)
        if endereco.path != "/3/search/movie":
            numero = int(endereco.path.rsplit("/", 1)[1])
            return json.dumps({"imdb_id": f"tt{numero}"}).encode()
        consulta = {c: v[0] for c, v in parse_qs(endereco.query).items()}
        self.buscas.append((consulta["query"], consulta.get("year")))
        busca, ano = cultura.simplificar(consulta["query"]), consulta.get("year")
        return json.dumps(
            {
                "results": [
                    f
                    for f in self.filmes.values()
                    if busca in map(cultura.simplificar, (f["title"], f["original_title"]))
                    and (not ano or ano in f.get("anos", [f["release_date"][:4]]))
                ]
            }
        ).encode()


# O filme francês de 2008 estreou no Brasil em 2009: o filtro de ano do TMDB também o traz.
FRANCES = achado("Um Conto de Natal", "2008-05-21", 50, "Un conte de Noël", "/frances.jpg")
FRANCES["anos"] = ["2008", "2009"]
SCROOGE = achado("Os Fantasmas de Scrooge", "2009-11-04", 9, "A Christmas Carol", "/scrooge.jpg")
EDWARD = achado("Edward Mãos de Tesoura", "1990-12-07", 9, "Edward Scissorhands", "/edward.jpg")
MARCEL = achado(
    "Marcel, le Père Noël (et le petit livreur de pizzas)", "2024-11-20", 1, cartaz="/marcel.jpg"
)
POLAR = achado("O Expresso Polar", "2004-11-10", 9, "The Polar Express", "/polar.jpg")


def do_santa_tereza(tmp_path, *filmes, memoria=None):
    """Da página do cinema até o cartaz: {título: evento}."""
    pagina = (Path(__file__).parent / "fixtures/cine_santa_tereza.html").read_text(encoding="utf-8")
    hoje = date(2026, 12, 12)
    linhas = [
        {"url": f"https://x.example/{i}", "payload": s, "sumiu": False}
        for i, s in enumerate(ler_sessoes(pagina, hoje))
    ]
    dados = {"filmes": [], "eventos": cultura.preparar_eventos(linhas, hoje)}
    arquivo = tmp_path / "cartazes.json"
    if memoria:
        arquivo.write_text(json.dumps(memoria), encoding="utf-8")
    cartazes.preencher(dados, arquivo, Catalogo(*filmes), "x", hoje)
    return {e["titulo"]: (e["foto"] or "").rsplit("/", 1)[-1] for e in dados["eventos"]}


def test_cartazes_do_santa_tereza(tmp_path):
    fotos = do_santa_tereza(tmp_path, FRANCES, SCROOGE, EDWARD, MARCEL, POLAR)
    assert {titulo: foto for titulo, foto in fotos.items() if foto} == {
        "O Expresso Polar": "polar.jpg",
        "Um Conto de Natal - Os Fantasmas de Scrooge": "scrooge.jpg",
        "Edward, Mãos de Tesoura": "edward.jpg",
        "Marcel, o Papai Noel e o Pequeno Entregador de Pizzas": "marcel.jpg",
    }


def test_sem_o_filme_certo_fica_sem_cartaz_mesmo_com_memoria_antiga(tmp_path):
    scrooge = "Um Conto de Natal - Os Fantasmas de Scrooge"
    antiga = {
        f"{scrooge}|2009": {
            "url": cartazes.IMAGENS + "/frances.jpg", "imdb": "tt0993789", "em": "2026-12-11",
        }
    }  # fmt: skip
    assert do_santa_tereza(tmp_path, FRANCES, memoria=antiga)[scrooge] == ""


def test_parte_do_titulo_pede_o_ano_exato_e_um_filme_so():
    def buscar(*filmes):
        titulo = "Um Conto de Natal - Os Fantasmas de Scrooge"
        ficha = cartazes.buscar(titulo, 2009, None, Catalogo(*filmes), "x", HOJE)
        return ficha and ficha["url"].rsplit("/", 1)[-1]

    assert buscar(FRANCES) is None
    assert buscar(FRANCES, SCROOGE) == "scrooge.jpg"
    # O TMDB pode informar a estreia brasileira: aí há dois candidatos, e não dá para saber.
    assert buscar({**FRANCES, "release_date": "2009-01-01"}, SCROOGE) is None


def test_refilmagem_vale_a_do_ano_certo():
    outro = achado("Um Conto de Natal", "2008-12-01", 99, "A Christmas Carol", "/outro.jpg")
    catalogo = Catalogo(outro | {"anos": ["2009"]}, SCROOGE)
    ficha = cartazes.buscar("Qualquer", 2009, "A Christmas Carol", catalogo, "x", HOJE)
    assert ficha["url"].endswith("/scrooge.jpg")
    assert catalogo.buscas == [("A Christmas Carol", "2009")]


def test_nota_do_imdb():
    import gzip

    class Arquivo:
        def obter(self, url):
            linhas = "tconst\taverageRating\tnumVotes\ntt1\t8.1\t900\ntt2\t9.9\t3\n"
            return gzip.compress(linhas.encode())

    dados = {"filmes": [{"imdb": "tt1"}, {"imdb": "tt2"}, {"imdb": None}], "eventos": []}
    cartazes.notas_do_imdb(dados, Arquivo())
    assert [f.get("nota_imdb") for f in dados["filmes"]] == [8.1, None, None]


def test_tmdb_fora_do_ar_nao_derruba(tmp_path):
    class Quebrado:
        pedidos = 0

        def obter(self, url, cabecalhos):
            self.pedidos += 1
            raise OSError("fora do ar")

    dados = {"filmes": [{"titulo": f"F{i}", "foto": None} for i in range(9)], "eventos": []}
    cliente = Quebrado()
    cartazes.preencher(dados, tmp_path / "c.json", cliente, "segredo", HOJE)
    assert cliente.pedidos == cartazes.FALHAS_SEGUIDAS
    assert all(f["foto"] is None for f in dados["filmes"])
