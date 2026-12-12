"""Cartaz, gêneros e países dos filmes, pela API oficial do TMDB (https://www.themoviedb.org).

O cartaz é só para o que não tem foto própria. Na dúvida sobre qual é o filme, fica sem cartaz.
As condições de uso estão em docs/decisoes/0006-fotos-dos-itens.md.
"""

import gzip
import json
import re
from collections.abc import Iterator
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
        chave = f"{item['titulo']}|{item.get('ano') or ''}"
        achado = novos.get(chave) or antigos.get(chave)
        if not achado or _venceu(achado, hoje):
            if falhas >= FALHAS_SEGUIDAS:
                continue
            try:
                ficha = buscar(item["titulo"], item.get("ano"), cliente, token, hoje)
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
    titulo: str, ano: int | None, cliente: ClienteEducado, token: str, hoje: date
) -> dict[str, Any] | None:
    nomes = [_SOBRA.sub("", titulo).strip()]
    if ano:
        # "O Grinch: especial de Natal": com o ano, dá para arriscar cada parte do título.
        partes = re.split(r":\s|\s[-–]\s", nomes[0])
        nomes += partes if len(partes) > 1 else []
    for nome in nomes:
        consulta = {
            "query": nome,
            "language": "pt-BR",
            "region": "BR",
            **({"year": ano} if ano else {}),
        }
        resposta = cliente.obter(
            f"{BUSCA}?{urlencode(consulta)}", {"Authorization": f"Bearer {token}"}
        )
        # O nome inteiro guarda o "(Relançamento)", que diz de que época é o filme.
        procurado = titulo if nome == nomes[0] else nome
        if filme := escolher(json.loads(resposta)["results"], procurado, ano, hoje):
            endereco = f"{FICHA}/{filme['id']}?language=pt-BR"
            ficha = json.loads(cliente.obter(endereco, {"Authorization": f"Bearer {token}"}))
            return {
                "url": IMAGENS + filme["poster_path"],
                "generos": [g["name"] for g in ficha.get("genres", [])],
                "paises": ficha.get("origin_country", []),
                # Média de quem votou no TMDB; com poucos votos não quer dizer nada.
                "nota": ficha.get("vote_average") if ficha.get("vote_count", 0) >= 50 else None,
                "imdb": ficha.get("imdb_id"),
            }
    return None


def escolher(
    resultados: list[dict[str, Any]], titulo: str, ano: int | None, hoje: date
) -> dict[str, Any] | None:
    """O mais popular entre os de mesmo nome e mesma época."""
    procurado = _SOBRA.sub("", titulo).strip()
    relancamento = bool(_RELANCAMENTO.search(titulo))

    def serve(r: dict[str, Any]) -> bool:
        lancado = r.get("release_date") or ""
        if not r.get("poster_path") or not lancado:
            return False
        if ano:
            epoca = abs(int(lancado[:4]) - ano) <= 1
        else:
            # Em cartaz, a não ser que o cinema diga o contrário, é filme novo.
            epoca = relancamento or lancado >= (hoje - timedelta(days=730)).isoformat()
        nomes = (r["title"], r["original_title"])
        return epoca and any(cultura.mesmo_filme(procurado, n) for n in nomes)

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
