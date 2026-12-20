"""Notícias repetidas: a mesma notícia em dois veículos vira um cartão só, sem IA.

Duas notícias são a mesma quando saem com até 48 horas de distância e os títulos dividem ao
menos 75% das palavras que contam (sem acento, sem palavras vazias, plural e terminação cortados).
Os números do título também precisam bater: "previsão de sábado (12/12)" e "de domingo (13/12)"
são notícias diferentes, por mais parecidas que sejam.

O cartão fica com a versão publicada primeiro; as outras viram "também em", com o link de cada
veículo. Medido no radar de 10 a 14/12/2026 (1.568 notícias, 31 repetidas): a 70%, "Câmara
aprova a PEC; texto segue para a promulgação" já se junta a "Senado aprova a PEC; texto segue
para a Câmara"; abaixo disso, "alerta de chuva em BH" se junta a "alerta em Contagem". Para entrar
num grupo, a notícia precisa ser a mesma que cada uma das que já estão nele, e não só uma delas.
"""

import re
import unicodedata
from collections import Counter, deque
from datetime import datetime, timedelta
from typing import Any

from pipeline.em_alta import FONTES_FORA, PARADAS

JANELA = timedelta(hours=48)
PARECIDAS = 0.75
# No mesmo veículo, títulos quase iguais costumam ser notícias irmãs ("os senadores do PL que
# votaram a favor", "os deputados do PL que votaram a favor"): só junta o que é quase idêntico,
# como a mesma notícia publicada duas vezes ou com um erro de digitação corrigido.
NO_MESMO_VEICULO = 0.85
# Com menos que isso em comum, dois títulos curtos se parecem por acaso.
MINIMO_EM_COMUM = 3


def _sem_acento(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()


_VAZIAS = {_sem_acento(p) for p in PARADAS}


def chaves(titulo: str) -> frozenset[str]:
    """As palavras que contam, numa forma curta: "investigação" e "investigar" viram "investi"."""
    achadas = set()
    for palavra in re.findall(r"[a-z0-9]+", _sem_acento(titulo or "")):
        if palavra in _VAZIAS or (len(palavra) < 3 and not palavra.isdigit()):
            continue
        if len(palavra) > 4 and palavra.endswith("s"):
            palavra = palavra[:-1]
        achadas.add(palavra[:7])
    return frozenset(achadas)


def numeros(titulo: str) -> frozenset[str]:
    return frozenset(n.lstrip("0") or "0" for n in re.findall(r"\d+", titulo or ""))


def mesma(
    a: frozenset[str],
    b: frozenset[str],
    num_a: frozenset[str],
    num_b: frozenset[str],
    minimo: float,
) -> bool:
    """Se dois títulos, já em chaves e números, contam a mesma notícia."""
    if num_a and num_b and num_a != num_b:
        return False
    comum = len(a & b)
    return comum >= MINIMO_EM_COMUM and comum / len(a | b) >= minimo


def grupos(noticias: list[dict[str, Any]]) -> list[list[int]]:
    """As posições das notícias que são a mesma, em grupos de duas ou mais.

    Só compara quem saiu na mesma janela de 48 horas e divide ao menos três palavras, para não
    comparar cada notícia do ano com todas as outras.
    """
    quando = [datetime.fromisoformat(n["data"]) for n in noticias]
    # Sem palavras, não se junta a ninguém.
    palavras = [frozenset() if n["fonte"] in FONTES_FORA else chaves(n["titulo"]) for n in noticias]
    nums = [numeros(n["titulo"]) for n in noticias]

    def iguais(i: int, j: int) -> bool:
        minimo = NO_MESMO_VEICULO if noticias[i]["fonte"] == noticias[j]["fonte"] else PARECIDAS
        return mesma(palavras[i], palavras[j], nums[i], nums[j], minimo)

    grupo_de: dict[int, list[int]] = {}
    indice: dict[str, set[int]] = {}
    janela: deque[int] = deque()
    for i in sorted(range(len(noticias)), key=lambda k: quando[k]):
        while janela and quando[i] - quando[janela[0]] > JANELA:
            velha = janela.popleft()
            for p in palavras[velha]:
                indice[p].discard(velha)
        em_comum = Counter(j for p in palavras[i] for j in indice.get(p, ()))
        candidatos = [j for j, quantas in em_comum.most_common() if quantas >= MINIMO_EM_COMUM]
        for j in candidatos:
            grupo = grupo_de.get(j, [j])
            if all(iguais(i, k) for k in grupo):
                grupo.append(i)
                for k in grupo:
                    grupo_de[k] = grupo
                break
        janela.append(i)
        for p in palavras[i]:
            indice.setdefault(p, set()).add(i)

    unicos = {id(g): g for g in grupo_de.values()}
    return [sorted(g) for g in unicos.values()]


def juntar(noticias: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """A lista sem as repetidas, na ordem recebida. A versão que fica, a mais antiga do grupo,
    ganha `tambem`: um link por veículo que repetiu a notícia, do primeiro ao último."""
    sai: set[int] = set()
    tambem: dict[int, list[dict[str, str]]] = {}
    for grupo in grupos(noticias):
        ordem = sorted(grupo, key=lambda k: (noticias[k]["data"], k))
        fica, resto = ordem[0], ordem[1:]
        sai.update(resto)
        vistas = {noticias[fica]["fonte"]}
        for k in resto:
            if noticias[k]["fonte"] in vistas:
                continue
            vistas.add(noticias[k]["fonte"])
            tambem.setdefault(fica, []).append(
                {"fonte": noticias[k]["fonte"], "url": noticias[k]["url"]}
            )
    return [
        {**n, "tambem": tambem[i]} if i in tambem else n
        for i, n in enumerate(noticias)
        if i not in sai
    ]
