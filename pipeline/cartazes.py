"""Cartaz, gêneros e países dos filmes, pela API oficial do TMDB (https://www.themoviedb.org).

O cartaz é só para o que não tem foto própria. Na dúvida sobre qual é o filme, fica sem cartaz.
As condições de uso estão em docs/decisoes/0006-fotos-dos-itens.md.
"""

import gzip
import json
import re
from collections.abc import Callable, Iterable, Iterator
from datetime import date, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from connectors.http import ClienteEducado
from pipeline import cultura

BUSCA = "https://api.themoviedb.org/3/search/movie"
FICHA = "https://api.themoviedb.org/3/movie"
# Arquivo oficial do IMDb, liberado para uso pessoal e não comercial, como o deste site.
NOTAS_IMDB = "https://datasets.imdbws.com/title.ratings.tsv.gz"
IMAGENS = "https://image.tmdb.org/t/p/w342"
CREDITO = "Cartaz: TMDB"
FALHAS_SEGUIDAS = 3
# O TMDB pede para não guardar nada por mais de 6 meses.
VALE_POR = {True: timedelta(days=90), False: timedelta(days=3)}

_RELANCAMENTO = re.compile(r"relan[çc]|anivers[áa]rio|\d+ anos", re.I)
_SOBRA = re.compile(r"\(.*?\)|\s+e mais \d+$")


def preencher(
    dados: dict[str, Any], memoria: Path, cliente: ClienteEducado, token: str, hoje: date
) -> None:
    """Põe gêneros e países nos filmes, e o cartaz nos sem foto. `memoria` evita repetições."""
    antigos = json.loads(memoria.read_text(encoding="utf-8")) if memoria.exists() else {}
    novos: dict[str, dict[str, Any]] = {}
    falhas = 0
    for item in _filmes(dados):
        original = item.get("titulo_original")
        # Com o título original na chave, o filme é procurado de novo quando a fonte o informa, e o
        # que foi guardado pela busca antiga, que trocava de filme, deixa de valer.
        chave = f"{item['titulo']}|{item.get('ano') or ''}|{original or ''}"
        achado = novos.get(chave) or antigos.get(chave)
        if not achado or _venceu(achado, hoje):
            if falhas >= FALHAS_SEGUIDAS:
                continue
            try:
                ficha = buscar(item["titulo"], item.get("ano"), original, cliente, token, hoje)
            except Exception as erro:
                falhas += 1
                print(f"TMDB: {item['titulo']} ({type(erro).__name__}: {erro})")
                continue
            falhas = 0
            achado = {**(ficha or {"url": None}), "em": hoje.isoformat()}
        novos[chave] = achado
        item |= {c: achado.get(c, []) for c in ("generos", "paises")}
        item["nota"] = achado.get("nota")
        item["imdb"] = achado.get("imdb")
        if achado["url"] and not item.get("foto"):
            item |= {"foto": achado["url"], "credito": CREDITO}
    memoria.write_text(json.dumps(novos, ensure_ascii=False), encoding="utf-8", newline="\n")
    sem = [chave for chave, achado in novos.items() if not achado["url"]]
    print(f"TMDB: {len(novos) - len(sem)} cartazes. Sem cartaz: {', '.join(sem) or 'nenhum'}")


def _filmes(dados: dict[str, Any]) -> Iterator[dict[str, Any]]:
    yield from dados["filmes"]
    # Sessão avulsa pode ser de qualquer época: só com o ano dá para saber qual é o filme.
    yield from (e for e in dados["eventos"] if e["categoria"] == "cinema" and e.get("ano"))


def _venceu(achado: dict[str, Any], hoje: date) -> bool:
    if achado["url"] and "imdb" not in achado:
        return True  # de antes de guardarmos a ficha
    return hoje - date.fromisoformat(achado["em"]) > VALE_POR[bool(achado["url"])]


def buscar(
    titulo: str,
    ano: int | None,
    original: str | None,
    cliente: ClienteEducado,
    token: str,
    hoje: date,
) -> dict[str, Any] | None:
    def obter(endereco: str, **consulta: Any) -> dict[str, Any]:
        consulta = {"language": "pt-BR", **consulta}
        cabecalhos = {"Authorization": f"Bearer {token}"}
        return json.loads(cliente.obter(f"{endereco}?{urlencode(consulta)}", cabecalhos))

    def pesquisar(nome: str, ano: int | None) -> list[dict[str, Any]]:
        do_ano = {"year": ano} if ano else {}
        return obter(BUSCA, query=nome, region="BR", **do_ano)["results"]

    filme = _achar(titulo, ano, original, pesquisar, hoje)
    if not filme:
        return None
    ficha = obter(f"{FICHA}/{filme['id']}")
    return {
        "url": IMAGENS + filme["poster_path"],
        "generos": [g["name"] for g in ficha.get("genres", [])],
        "paises": ficha.get("origin_country", []),
        # Média de quem votou no TMDB; com poucos votos não quer dizer nada.
        "nota": ficha.get("vote_average") if ficha.get("vote_count", 0) >= 50 else None,
        "imdb": ficha.get("imdb_id"),
    }


def _achar(
    titulo: str,
    ano: int | None,
    original: str | None,
    pesquisar: Callable[[str, int | None], list[dict[str, Any]]],
    hoje: date,
) -> dict[str, Any] | None:
    """O título original vem primeiro; depois, o brasileiro; por último, as partes dele."""
    nome = _SOBRA.sub("", titulo).strip()
    if ano and original:
        # O ano da ficha é o de produção; o do TMDB, o da estreia. Sem o filtro, aparece também
        # quem estreou no ano seguinte.
        for filtro in (ano, None):
            iguais = _de_mesmo_nome(pesquisar(original, filtro), original, ano, ["original_title"])
            if iguais:
                return iguais[0]
        # A fonte pode abreviar o original ("Polar Express"): aí só serve o nome brasileiro igual.
        iguais = _de_mesmo_nome(pesquisar(nome, ano), nome, ano)
        return iguais[0] if iguais else None

    if filme := escolher(pesquisar(nome, ano), titulo, ano, hoje):
        return filme
    partes = re.split(r":\s|\s[-–]\s", nome)
    if not ano or len(partes) == 1:
        return None
    # "O Grinch: especial de Natal": com o ano, dá para arriscar cada parte do título. Uma parte
    # pode ser o nome de outro filme: só serve o mesmo nome no mesmo ano, e se for um só.
    achados = {
        r["id"]: r
        for parte in partes
        for r in _de_mesmo_nome(pesquisar(parte, ano), parte, ano, folga=0)
    }
    return next(iter(achados.values())) if len(achados) == 1 else None


def _de_mesmo_nome(
    resultados: list[dict[str, Any]],
    nome: str,
    ano: int,
    campos: Iterable[str] = ("title", "original_title"),
    folga: int = 1,
) -> list[dict[str, Any]]:
    """Os de nome igual, com cartaz e da mesma época; primeiro os do ano certo e mais populares."""

    def distancia(r: dict[str, Any]) -> int:
        return abs(int(r["release_date"][:4]) - ano)

    iguais = [
        r
        for r in resultados
        if r.get("poster_path")
        and r.get("release_date")
        and distancia(r) <= folga
        and any(cultura.simplificar(nome) == cultura.simplificar(r[c]) for c in campos)
    ]
    return sorted(iguais, key=lambda r: (distancia(r), -(r.get("popularity") or 0)))


def escolher(
    resultados: list[dict[str, Any]], titulo: str, ano: int | None, hoje: date
) -> dict[str, Any] | None:
    """O mais popular entre os de mesmo nome e mesma época."""
    procurado = _SOBRA.sub("", titulo).strip()
    if ano and (iguais := _de_mesmo_nome(resultados, procurado, ano)):
        return iguais[0]
    relancamento = bool(_RELANCAMENTO.search(titulo))

    def serve(r: dict[str, Any]) -> bool:
        lancado = r.get("release_date") or ""
        if not r.get("poster_path") or not lancado:
            return False
        nomes = [n for n in (r["title"], r["original_title"]) if cultura.mesmo_filme(procurado, n)]
        if ano:
            # O TMDB pode ter um subtítulo a mais. Um nome mais curto seria só parte do procurado.
            tamanho = len(cultura.simplificar(procurado))
            mais_longo = any(len(cultura.simplificar(n)) >= tamanho for n in nomes)
            return int(lancado[:4]) == ano and mais_longo
        # Em cartaz, a não ser que o cinema diga o contrário, é filme novo.
        epoca = relancamento or lancado >= (hoje - timedelta(days=730)).isoformat()
        return epoca and bool(nomes)

    def nota(r: dict[str, Any]) -> tuple[bool, float]:
        igual = cultura.simplificar(procurado) in map(
            cultura.simplificar, (r["title"], r["original_title"])
        )
        return igual, r.get("popularity") or 0

    return max(filter(serve, resultados), key=nota, default=None)


def notas_do_imdb(dados: dict[str, Any], cliente: ClienteEducado) -> None:
    """Põe a nota do IMDb em quem tem código IMDb, se tiver pelo menos 50 votos."""
    itens = [i for i in _filmes(dados) if i.get("imdb")]
    if not itens:
        return
    procurados = {i["imdb"] for i in itens}
    notas = {}
    for linha in gzip.decompress(cliente.obter(NOTAS_IMDB)).decode().splitlines()[1:]:
        codigo, nota, votos = linha.split("\t")
        if codigo in procurados and int(votos) >= 50:
            notas[codigo] = float(nota)
    for item in itens:
        item["nota_imdb"] = notas.get(item["imdb"])
    print(f"IMDb: nota de {sum(i['nota_imdb'] is not None for i in itens)} de {len(itens)} filmes")
