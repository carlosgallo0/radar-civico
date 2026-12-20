"""As principais do dia do New York Times, que publica muito. Por regras, sem IA.

Por dia (de Brasília), no máximo oito. Vem primeiro o que também esteve na capa do jornal e o
assunto que outra fonte do Radar também deu; depois, o mais recente. Uma notícia por assunto e
no máximo duas por região, para uma crise só não tomar a lista. Ver
docs/decisoes/0017-new-york-times.md.
"""

import re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any

from connectors.nytimes import PRAZO, sem_acento

FONTE = "nytimes"
POR_DIA = 8
POR_REGIAO = 2
# Duas notícias do jornal com tantos nomes em comum são o mesmo assunto.
MESMO_ASSUNTO = 3
# Outra fonte deu o mesmo assunto se cita tantos nomes da notícia, com até 48 horas de distância.
EM_OUTRA_FONTE = 2
DISTANCIA = timedelta(hours=48)
BRASILIA = timezone(timedelta(hours=-3))

# /2026/12/20/world/asia/… entra; vídeo, boletim, obituário de artista e livros ficam de fora.
_SECAO = re.compile(
    r"^https://www\.nytimes\.com/\d{4}/\d\d/\d\d/"
    r"(?:world/(?P<regiao>[a-z]+)|(?P<secao>world|us/politics|business|climate|science"
    r"|technology|health))/"
)

# Citados em quase tudo: não dizem qual é o assunto.
COMUNS = {
    "trump", "united states", "europe", "asia", "africa", "middle east", "latin america",
    "european union", "united nations",
}  # fmt: skip

# As outras fontes são quase todas em português. O que não está aqui se escreve igual ou quase.
EM_PORTUGUES = {
    "afghanistan": "afeganistao", "algeria": "argelia", "belgium": "belgica",
    "brazil": "brasil", "cameroon": "camaroes", "egypt": "egito", "england": "inglaterra",
    "ethiopia": "etiopia", "finland": "finlandia", "france": "franca", "gaza strip": "gaza",
    "germany": "alemanha", "great britain": "reino unido", "greece": "grecia",
    "greenland": "groenlandia", "hungary": "hungria", "iran": "ira", "iraq": "iraque",
    "ireland": "irlanda", "italy": "italia", "japan": "japao", "jordan": "jordania",
    "kenya": "quenia", "kyiv": "kiev", "lebanon": "libano", "libya": "libia",
    "morocco": "marrocos", "netherlands": "holanda", "north korea": "coreia do norte",
    "norway": "noruega", "pakistan": "paquistao", "philippines": "filipinas",
    "poland": "polonia", "romania": "romenia", "saudi arabia": "arabia saudita",
    "serbia": "servia", "south africa": "africa do sul", "south korea": "coreia do sul",
    "spain": "espanha", "sudan": "sudao", "sweden": "suecia", "switzerland": "suica",
    "syria": "siria", "turkey": "turquia", "ukraine": "ucrania", "yemen": "iemen",
    "zelensky": "zelenski",
}  # fmt: skip


def regiao(url: str) -> str | None:
    """A editoria, ou None se a notícia não entra na disputa."""
    achado = _SECAO.match(url)
    return (achado["regiao"] or achado["secao"]) if achado else None


def _procura(nome: str) -> re.Pattern:
    formas = {nome, EM_PORTUGUES.get(nome, nome)}
    return re.compile(rf"\b(?:{'|'.join(re.escape(f) for f in sorted(formas))})\b")


def em_outra_fonte(
    nomes: set[str], publicado_em: datetime, outras: list[tuple[datetime, str]]
) -> bool:
    buscas = [_procura(n) for n in nomes]
    return any(
        abs(publicado_em - quando) <= DISTANCIA
        and sum(bool(b.search(texto)) for b in buscas) >= EM_OUTRA_FONTE
        for quando, texto in outras
    )


def escolher(
    noticias: list[dict[str, Any]], detalhes: dict[str, dict[str, Any]], agora: datetime
) -> list[dict[str, Any]]:
    """As notícias recebidas, na mesma ordem, só com as principais do New York Times.

    `detalhes` traz, por endereço, `na_capa` e `nomes`, do conector.
    """
    desde = agora - PRAZO
    outras = [
        (n["publicado_em"], sem_acento(f"{n['titulo']} {n['linha_fina'] or ''}"))
        for n in noticias
        if n["source_id"] != FONTE and n["publicado_em"] >= desde - DISTANCIA
    ]
    por_dia: dict[date, list[tuple]] = defaultdict(list)
    for n in noticias:
        onde = regiao(n["url"])
        if n["source_id"] != FONTE or n["publicado_em"] < desde or not onde:
            continue
        detalhe = detalhes.get(n["url"], {})
        na_capa = bool(detalhe.get("na_capa"))
        if onde == "canada" and not na_capa:
            continue  # o feed traz a edição local do Canadá
        nomes = set(detalhe.get("nomes") or []) - COMUNS
        pontos = na_capa + em_outra_fonte(nomes, n["publicado_em"], outras)
        dia = n["publicado_em"].astimezone(BRASILIA).date()
        por_dia[dia].append((pontos, n["publicado_em"], n["url"], onde, nomes))

    ficam: set[str] = set()
    for candidatas in por_dia.values():
        regioes: Counter[str] = Counter()
        assuntos: list[set[str]] = []
        for _, _, url, onde, nomes in sorted(candidatas, key=lambda c: c[:3], reverse=True):
            if len(assuntos) == POR_DIA:
                break
            repete = any(len(nomes & outro) >= MESMO_ASSUNTO for outro in assuntos)
            if repete or regioes[onde] == POR_REGIAO:
                continue
            ficam.add(url)
            regioes[onde] += 1
            assuntos.append(nomes)
    return [n for n in noticias if n["source_id"] != FONTE or n["url"] in ficam]
