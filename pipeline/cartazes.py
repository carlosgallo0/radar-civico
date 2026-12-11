"""Cartazes de filmes, pela API oficial do TMDB (https://www.themoviedb.org).

Só para o que não tem foto própria. Na dúvida sobre qual é o filme, fica sem cartaz. As condições
de uso estão em docs/decisoes/0006-fotos-dos-itens.md.
"""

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
    """Põe o endereço do cartaz nos filmes sem foto. `memoria` evita repetir as buscas."""
    antigos = json.loads(memoria.read_text(encoding="utf-8")) if memoria.exists() else {}
    novos: dict[str, dict[str, Any]] = {}
    falhas = 0
    for item in _sem_foto(dados):
        chave = f"{item['titulo']}|{item.get('ano') or ''}"
        achado = novos.get(chave) or antigos.get(chave)
        if not achado or _venceu(achado, hoje):
            if falhas >= FALHAS_SEGUIDAS:
                continue
            try:
                url = buscar(item["titulo"], item.get("ano"), cliente, token, hoje)
            except Exception as erro:
                falhas += 1
                print(f"TMDB: {item['titulo']} ({type(erro).__name__}: {erro})")
                continue
            falhas = 0
            achado = {"url": url, "em": hoje.isoformat()}
        novos[chave] = achado
        if achado["url"]:
            item |= {"foto": achado["url"], "credito": CREDITO}
    memoria.write_text(json.dumps(novos, ensure_ascii=False), encoding="utf-8", newline="\n")
    sem = [chave for chave, achado in novos.items() if not achado["url"]]
    print(f"TMDB: {len(novos) - len(sem)} cartazes. Sem cartaz: {', '.join(sem) or 'nenhum'}")


def _sem_foto(dados: dict[str, Any]) -> Iterator[dict[str, Any]]:
    yield from (f for f in dados["filmes"] if not f.get("foto"))
    # Sessão avulsa pode ser de qualquer época: só com o ano dá para saber qual é o filme.
    yield from (
        e
        for e in dados["eventos"]
        if e["categoria"] == "cinema" and e.get("ano") and not e.get("foto")
    )


def _venceu(achado: dict[str, Any], hoje: date) -> bool:
    return hoje - date.fromisoformat(achado["em"]) > VALE_POR[bool(achado["url"])]


def buscar(
    titulo: str, ano: int | None, cliente: ClienteEducado, token: str, hoje: date
) -> str | None:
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
            return IMAGENS + filme["poster_path"]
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
