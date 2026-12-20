"""Eixo, tema, épicos e assuntos das notícias do New York Times, pelas etiquetas do próprio jornal.

O jornal marca cada notícia com a seção e com etiquetas de assunto ("Floods", "Budgets and
Budgeting"), lugar, pessoa e organização, da mais para a menos importante. Elas dizem melhor do
que fala a notícia que as palavras em português de `classificar.py` e `epicos.py`, e dispensam
analisar o texto, o que os termos do jornal não permitem (docs/decisoes/0017-new-york-times.md).
"""

import re
import unicodedata
from typing import Any

from pipeline import epicos

FONTE = "nytimes"

# /2026/12/20/world/asia/… é "world". Vídeo, boletim e opinião não são notícia: ficam de fora.
_SECAO = re.compile(
    r"^https://www\.nytimes\.com/(?:(?:live|interactive)/)?\d{4}/\d\d/\d\d/"
    r"(us/politics|world|us|business|climate|science|technology|health|well|arts|movies|books"
    r"|theater)/"
)
# Nestas, a seção já diz o eixo; nas outras (world, us), quem diz são as etiquetas.
_DA_SECAO = {
    "us/politics": ("politica", "noticias"),
    "business": ("economia", "economia"),
    "technology": ("economia", "economia"),
    "climate": ("economia", "ambiente"),
    "science": ("economia", "outros"),
    "health": ("economia", "saude"),
    "well": ("economia", "saude"),
    "arts": ("cultura", "noticias"),
    "movies": ("cultura", "noticias"),
    "books": ("cultura", "noticias"),
    "theater": ("cultura", "noticias"),
}


def _e(*comecos: str) -> re.Pattern:
    """Etiquetas que têm uma palavra com um destes começos."""
    return re.compile(rf"\b(?:{'|'.join(comecos)})", re.IGNORECASE)


# Vale a primeira etiqueta que combinar com alguma linha.
_TEMAS = [
    (_e("accidents?\\b", "murders", "homicides", "drug abuse and traffic", "robberies",
        "frauds and swindling", "kidnapping", "missing persons", "mass shootings", "arson"),
     ("economia", "ocorrencias")),
    (_e("museums", "music", "movies", "books and lit", "writing and writers", "art\\b", "theater",
        "archaeology", "culture", "dancing", "television", "architecture", "festivals"),
     ("cultura", "noticias")),
    (_e("floods", "wildfires", "weather", "hurricanes", "earthquakes", "drought", "heat and",
        "extreme heat", "global warming", "greenhouse", "environment", "endangered", "glaciers",
        "water pollution", "air pollution", "forests", "conservation", "volcanoes",
        "disasters"), ("economia", "ambiente")),
    (_e("ebola", "epidemics", "disease", "medicine", "hospitals", "vaccin", "cancer", "dementia",
        "mental health", "health", "viruses"), ("economia", "saude")),
    (_e("education", "colleges", "schools", "teachers"), ("economia", "educacao")),
    (_e("real estate", "affordable housing", "homeless", "area planning"), ("economia", "obras")),
    (_e("transit", "subways", "railroads", "airlines", "airports", "ships and shipping"),
     ("economia", "transporte")),
    (_e("economic conditions", "economy", "labor and jobs", "international trade", "inflation",
        "banking", "stocks", "gross domestic", "power failures", "energy", "oil \\(", "coal",
        "mines", "factories", "start-ups", "cyberattacks", "computer", "artificial intelligence",
        "travel", "agriculture", "customs \\("), ("economia", "economia")),
    (_e("international relations", "united states international", "diplomatic", "defense and mil",
        "war\\b", "russian invasion", "us and israeli attack", "iran-israel", "terrorism",
        "espionage", "peace process", "palestinians", "legislatures", "elections?\\b", "voting",
        "impeachment", "demonstrations", "law and legislation", "human rights", "civil rights",
        "freedom of", "immigration", "illegal immigration", "refugees", "right-wing",
        "anti-semitism", "holocaust", "discrimination", "race and ethnicity", "nuclear weapons",
        "embargoes", "surveillance", "royal families", "coups", "corruption",
        "prime ministers"), ("politica", "noticias")),
]  # fmt: skip
# Vêm junto de quase tudo: só decidem quando nenhuma outra decidiu.
_GERAIS = [
    (_e("sex crimes", "child abuse"), ("economia", "ocorrencias")),
    (_e("politics and gov", "united states politics", "decisions and verdicts", "courts"),
     ("politica", "noticias")),
]  # fmt: skip

# subtema (docs/taxonomia.yaml) → etiquetas
SUBTEMAS = {
    "moradia": _e("real estate", "affordable housing", "homeless", "renting and leasing",
                  "area planning", "evictions", "urban areas"),
    "mobilidade": _e("transit", "subways", "buses", "railroads", "roads and traffic", "traffic\\b",
                     "bicycles", "pedestrians"),
    "seguranca": _e("police", "murders", "homicides", "gun control", "gangs", "prisons",
                    "crime and criminals", "mass shootings", "organized crime"),
    "saneamento": _e("water pollution", "water\\b", "waste materials", "sewers", "recycling"),
    "clima": _e("floods", "wildfires", "weather", "hurricanes", "drought", "heat and",
                "extreme heat", "global warming", "greenhouse", "environment", "glaciers",
                "forests", "conservation of", "air pollution"),
    "ia_disrupcao": _e("artificial intelligence", "robots", "automation", "data centers",
                       "driverless", "gig economy", "chatgpt"),
    "emprego_renda": _e("labor and jobs", "layoffs", "wages", "unemployment", "strikes",
                        "organized labor", "workplace", "income", "food stamps", "poverty"),
    "empresas_investimentos": _e("start-ups", "mergers", "foreign investments", "factories",
                                 "shopping and retail", "company reports", "mines", "travel and",
                                 "small business", "bankruptcies", "banking"),
    "financas_publicas": _e("budgets", "federal budget", "taxation", "national debt",
                            "government shutdown", "social security"),
    "financas_privadas": _e("inflation", "personal finance", "consumer", "prices", "credit",
                            "interest rates"),
    "maquina_publica": _e("corruption", "government employees", "privatization",
                          "government contracts", "ethics and official"),
    "macroeconomia": _e("international trade", "customs \\(", "economic conditions", "economy",
                        "gross domestic", "oil \\(", "natural gas", "coal", "energy and power",
                        "alternative and renewable", "stocks", "currency", "gold", "agriculture",
                        "recession"),
    "conviver_cidade": _e("museums", "parks", "festivals", "loneliness", "volunteers",
                          "historic buildings", "theater", "philanthropy"),
    "aprendizado_atencao": _e("education", "colleges", "schools", "teachers", "social media",
                              "reading and writing", "cellular", "libraries"),
    "vida_longa": _e("ebola", "epidemics", "disease", "medicine", "hospitals", "vaccin", "cancer",
                     "dementia", "alzheimer", "mental health", "health", "elderly", "viruses",
                     "longevity"),
}  # fmt: skip
# As primeiras etiquetas dizem o assunto; as outras, o que a notícia só menciona.
PRINCIPAIS = 3

# Os nomes do jornal, em inglês, para achar o assunto do Em alta, quase sempre em português.
# O que não está aqui se escreve igual nas duas línguas.
EM_PORTUGUES = {
    "afghanistan": "afeganistao", "algeria": "argelia", "belgium": "belgica",
    "brazil": "brasil", "cameroon": "camaroes", "egypt": "egito", "england": "inglaterra",
    "ethiopia": "etiopia", "european union": "uniao europeia", "finland": "finlandia",
    "france": "franca", "gaza strip": "gaza", "germany": "alemanha",
    "great britain": "reino unido", "greece": "grecia", "greenland": "groenlandia",
    "hungary": "hungria", "iran": "ira", "iraq": "iraque", "ireland": "irlanda",
    "italy": "italia", "japan": "japao", "jordan": "jordania", "kenya": "quenia",
    "kyiv": "kiev", "lebanon": "libano", "libya": "libia", "morocco": "marrocos",
    "netherlands": "holanda", "north korea": "coreia do norte", "norway": "noruega",
    "pakistan": "paquistao", "philippines": "filipinas", "poland": "polonia",
    "romania": "romenia", "saudi arabia": "arabia saudita", "serbia": "servia",
    "south africa": "africa do sul", "south korea": "coreia do sul", "spain": "espanha",
    "sudan": "sudao", "sweden": "suecia", "switzerland": "suica", "syria": "siria",
    "turkey": "turquia", "ukraine": "ucrania", "united nations": "onu",
    "united states": "estados unidos", "yemen": "iemen", "zelensky": "zelenski",
}  # fmt: skip


def secao(url: str) -> str | None:
    """A editoria, ou None se não é notícia."""
    achado = _SECAO.match(url)
    return achado[1] if achado else None


def eixo_e_tema(url: str, etiquetas: list[str]) -> tuple[str, str]:
    da_secao = _DA_SECAO.get(secao(url) or "")
    if da_secao and da_secao != ("economia", "outros"):
        return da_secao
    for etiqueta in etiquetas:
        for palavras, destino in _TEMAS:
            # Na seção de ciência, só interessa o tema: o eixo é o dela.
            if palavras.search(etiqueta) and (not da_secao or destino[0] == da_secao[0]):
                return destino
    if da_secao:
        return da_secao
    gerais = (destino for p, destino in _GERAIS if any(p.search(e) for e in etiquetas))
    return next(gerais, ("economia", "outros"))


def marcar_epicos(etiquetas: list[str], tema: str) -> list[dict[str, Any]]:
    """Como `epicos.da_noticia`, pelas etiquetas: peso 1 nas primeiras, 0,5 nas outras."""
    if tema in epicos.SEM_EPICO:
        return []
    achados: dict[str, dict[str, Any]] = {}
    for sub in epicos.taxonomia().subtemas:
        onde = next((i for i, e in enumerate(etiquetas) if SUBTEMAS[sub.id].search(e)), None)
        if onde is None:
            continue
        if tema in epicos.SO_SANEAMENTO_E_CLIMA and sub.epico != "saneamento_clima":
            continue
        peso = epicos.PESO_TITULO if onde < PRINCIPAIS else epicos.PESO_LINHA_FINA
        epico = achados.setdefault(sub.epico, {"epico": sub.epico, "peso": 0.0, "subtemas": {}})
        epico["peso"] = max(epico["peso"], peso)
        epico["subtemas"][sub.id] = peso
    return list(achados.values())


def _simples(texto: str) -> str:
    decomposto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in decomposto if unicodedata.category(c) != "Mn").lower()


def por_nos_assuntos(
    em_alta: dict[str, Any], noticias: list[dict[str, Any]], nomes: dict[str, list[str]]
) -> None:
    """Põe cada notícia do jornal nos assuntos da semana que citam um nome marcado nela.

    A contagem do Em alta continua só com as outras fontes: `do_times` é uma lista à parte, com as
    posições em `noticias`, que os cartões de assunto do site somam às deles.
    """
    por_nome: dict[tuple[str, str], list[int]] = {}
    for i, n in enumerate(noticias):
        if n["fonte"] == FONTE:
            marcados = nomes.get(n["url"], [])
            for nome in {*marcados, *(EM_PORTUGUES.get(m, m) for m in marcados)}:
                por_nome.setdefault((n["eixo"], nome), []).append(i)
    for eixo, assuntos in em_alta["7d"]["mundo"]["eixos"].items():
        for assunto in assuntos:
            if achadas := por_nome.get((eixo, _simples(assunto["termo"]))):
                assunto["do_times"] = achadas
