import json
from datetime import date

import pytest

from pipeline import cartazes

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
    assert cartazes.buscar(nome, 2000, cliente, "x", HOJE)
    assert not cartazes.buscar(nome, None, cliente, "x", HOJE)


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
