"""Assembleia, Câmara dos Deputados e Senado para o site, no formato dos vereadores de BH.

Junta o que `almg_composicao`, `camara_composicao` e `senado_composicao` leram (quem está em
exercício e as comissões; ADR 0022) com os projetos que o Radar já coleta de cada casa (`almg`,
`camara_deputados`, `senado`). O cruzamento é pelo nome parlamentar, sem acento nem tratamento
("Deputada Fulana" → "fulana"), como em BH.

O que cada um assina aqui é o que passou pelos projetos lidos, não a lista completa: uma amostra,
e o site diz isso.
"""

import re
from collections import Counter
from math import ceil
from typing import Any

from connectors.cmbh_vereadores import chave
from connectors.leis import ESPECIES
from connectors.parlamento import CASAS
from pipeline.composicao import Partidos

FONTES = {"almg_composicao": "almg", "camara_composicao": "camara", "senado_composicao": "senado"}
# De onde vêm os projetos de cada casa.
PROJETOS = {"almg": "almg", "camara_deputados": "camara", "senado": "senado"}
CREDITO = {
    "almg": "Assembleia Legislativa de Minas Gerais",
    "camara": "Câmara dos Deputados",
    "senado": "Senado Federal",
}
LUGAR = {"almg": "mg", "camara": "br", "senado": "br"}
# Cada casa diz "sem partido" de um jeito.
SEM_PARTIDO = {"s/partido", "sem partido", "s.part.", ""}
# Grafias das casas que docs/partidos.yaml não conhece: a Câmara corta a sigla em oito letras nas
# comissões e escreve o Missão em caixa-alta. A sigla é a do site (lib/ideologia.ts), para o
# partido cair no campo certo.
GRAFIAS = {"REPUBLIC": "Republicanos", "MISSÃO": "Missão"}
_TRATAMENTO = re.compile(r"^(deputad[oa]|senador[a]?|dep\.|sen\.)\s+", re.IGNORECASE)
_COMISSAO = re.compile(
    r"^Comiss[ãa]o (Extraordin[áa]ria |Parlamentar de Inqu[ée]rito |Permanente )?"
    r"(de |do |da |dos |das )?",
    re.IGNORECASE,
)


def de_quem(nome: str) -> str:
    """ "Deputada Beatriz Cerqueira" → "beatriz cerqueira": o nome sem tratamento, para cruzar."""
    return chave(_TRATAMENTO.sub("", nome.strip()))


def nome_curto(nome: str) -> str:
    """ "Comissão de Constituição e Justiça" → "Constituição e Justiça"."""
    curto = _COMISSAO.sub("", nome).strip()
    return curto[:1].upper() + curto[1:] if curto else nome


def maioria(cadeiras: int) -> int:
    return cadeiras // 2 + 1


def tres_quintos(cadeiras: int) -> int:
    """O quórum de uma emenda à Constituição, federal ou mineira."""
    return ceil(cadeiras * 3 / 5)


def _sigla(escrita: str | None, partidos: Partidos) -> str | None:
    if not escrita or escrita.strip().lower() in SEM_PARTIDO:
        return None
    # Partido que não está em docs/partidos.yaml fica com a sigla da casa, em cinza no site.
    escrita = escrita.strip()
    return partidos.sigla(escrita) or GRAFIAS.get(escrita.upper(), escrita)


def projetos_por_autor(leis: list[dict[str, Any]]) -> dict[str, Counter]:
    """Quantos projetos cada nome assina, em cada casa."""
    contas: dict[str, Counter] = {casa: Counter() for casa in CASAS}
    vistos: set[tuple[str, str]] = set()
    for linha in leis:
        casa = PROJETOS.get(linha.get("fonte", ""))
        dados = linha["payload"]
        if not casa or ESPECIES.get(dados.get("sigla"), ("", ""))[1] != "projeto":
            continue
        # O mesmo projeto em duas versões conta uma vez só.
        if (linha["url"], casa) in vistos:
            continue
        vistos.add((linha["url"], casa))
        for autor in {de_quem(a["nome"]) for a in dados.get("autores") or []}:
            contas[casa][autor] += 1
    return contas


def preparar_casa(
    payload: dict[str, Any], projetos: Counter, partidos: Partidos, fonte_url: str
) -> dict[str, Any]:
    casa = CASAS[payload["casa"]]
    # Na comissão, o partido é o da lista de quem está em exercício, quando a pessoa está nela: a
    # página da comissão pode vir com a sigla cortada ou desatualizada.
    partido_de = {p["id"]: _sigla(p["partido"], partidos) for p in payload["parlamentares"]}
    comissoes = []
    for c in payload["comissoes"]:
        if not c["membros"]:
            continue  # CPI criada e ainda não instalada
        membros = [
            {
                **m,
                "partido": partido_de[m["id"]]
                if m["id"] in partido_de
                else _sigla(m["partido"], partidos),
                # A Assembleia escreve "Presidenta" quando é uma mulher.
                "presidente": (m["cargo"] or "").lower() in ("presidente", "presidenta"),
            }
            for m in c["membros"]
        ]
        # O presidente primeiro, depois os vices; os titulares antes dos suplentes.
        membros.sort(key=lambda m: (m["suplente"], not m["presidente"], m["cargo"] is None))
        comissoes.append({**c, "curto": nome_curto(c["nome"]), "membros": membros})

    pessoas = []
    for p in payload["parlamentares"]:
        dele = [
            {
                "id": c["id"],
                "nome": c["curto"],
                "tipo": c["tipo"],
                "cargo": m["cargo"],
                "suplente": m["suplente"],
            }
            for c in comissoes
            for m in c["membros"]
            if m["id"] == p["id"]
        ]
        pessoas.append(
            {
                **p,
                "id": f"{casa.id}-{p['id']}",
                "partido": _sigla(p["partido"], partidos),
                "credito": CREDITO[casa.id],
                "comissoes": dele,
                "conta": {"projetos": projetos[de_quem(p["nome"])]},
            }
        )
    n = len(pessoas)
    return {
        "id": casa.id,
        "nome": casa.nome,
        "lugar": LUGAR[casa.id],
        "membro": list(casa.membro),
        "cadeiras": casa.cadeiras,
        "maioria": maioria(casa.cadeiras),
        "tres_quintos": tres_quintos(casa.cadeiras),
        "lido_em": payload["lido_em"],
        "url": fonte_url,
        "em_exercicio": n,
        "membros": pessoas,
        "comissoes": comissoes,
    }


def preparar(
    linhas_por_fonte: dict[str, list[dict[str, Any]]],
    leis: list[dict[str, Any]],
    partidos: Partidos,
) -> dict[str, dict[str, Any]]:
    """`linhas_por_fonte`: as versões atuais do banco de cada fonte de composição."""
    projetos = projetos_por_autor(leis)
    casas = {}
    for fonte, casa in FONTES.items():
        linhas = linhas_por_fonte.get(fonte) or []
        if linhas:
            linha = max(linhas, key=lambda x: x["payload"]["lido_em"])
            casas[casa] = preparar_casa(linha["payload"], projetos[casa], partidos, linha["url"])
    return casas
