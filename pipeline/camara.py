"""Câmara de BH para o site: as comissões, os vereadores e o que cada um assina.

Junta três fontes: `cmbh_vereadores` (quem é quem), `cmbh_comissoes` (quem está em cada
comissão e as pautas) e as leis e os projetos do plenário (`cmbh`, `cmbh_plenario`). A autoria
de cada texto vem por extenso ("Ver.(a) Fulana"); o cruzamento é pelo nome parlamentar, sem
acento nem pontuação (`cmbh_vereadores.chave`).

O que um vereador assina aqui é o que passou pelas pautas lidas, não a lista completa dele:
essa fica na busca de proposições da Câmara, que recusa robôs (ADR 0007).
"""

import re
from collections import Counter
from datetime import date, timedelta
from typing import Any

from connectors.cmbh_vereadores import chave
from connectors.leis import ESPECIES, rotulo

# Pautas mais velhas que isso não entram na conta de ninguém nem vão para o site.
DIAS_DE_PAUTA = 120
DIAS_DE_RESUMO = 30
RECENTES_POR_VEREADOR = 6
PROJETOS = {"PL", "PLC", "PELO", "PRE", "PDL"}
# Na lista da comissão, as temporárias com página vêm nesta ordem.
ORDEM_DOS_TIPOS = {"permanente": 0, "cpi": 1, "processante": 2, "estudo": 3, "representacao": 4}
NOME_DO_TIPO = {
    "permanente": "Permanente",
    "cpi": "CPI",
    "processante": "Processante",
    "estudo": "Estudo",
    "representacao": "Representação",
    "pelo": "Emenda à Lei Orgânica",
    "veto": "Veto",
}
CREDITO_DA_FOTO = "Câmara Municipal de Belo Horizonte"


def ancora(nome: str) -> str:
    """O id do vereador na página: "Dra. Michelly Siqueira" → "dra-michelly-siqueira"."""
    return chave(nome).replace(" ", "-")


def rotulo_do_item(item: dict[str, Any]) -> str:
    """ "Projeto de lei 41/2025", "Requerimento de comissão 4.381/2026"."""
    if item.get("sigla") in ESPECIES:
        return rotulo(item)
    numero = f"{int(item['numero']):,}".replace(",", ".")
    return f"{item['especie']} {numero}/{item['ano']}"


def _curta(item: dict[str, Any]) -> str:
    """O selo do item: a sigla dos projetos ou a primeira palavra da espécie."""
    return item.get("sigla") or item["especie"].split()[0]


def _nomes(autores: list[dict]) -> list[str]:
    return [a["nome"] for a in autores]


def preparar_item(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "rotulo": rotulo_do_item(item),
        "selo": _curta(item),
        "projeto": item.get("sigla") in PROJETOS,
        "texto": item.get("ementa") or item.get("finalidade") or "",
        "solicitacao": item.get("solicitacao"),
        "turno": item.get("turno"),
        "autores": _nomes(item.get("autores") or []),
        "relator": item.get("relator"),
        "resultado": item.get("resultado"),
    }


def preparar(
    vereadores: list[dict],
    comissoes: list[dict],
    leis: list[dict],
    hoje: date,
) -> dict[str, Any]:
    """`vereadores` e `comissoes` são as versões atuais do banco; `leis`, as de BH."""
    lista = next((c["payload"] for c in comissoes if c["payload"]["registro"] == "lista"), None)
    paginas = {c["url"]: c["payload"] for c in comissoes if c["payload"]["registro"] == "comissao"}
    limite = hoje - timedelta(days=DIAS_DE_PAUTA)
    reunioes = sorted(
        (
            {**c["payload"], "url": c["url"]}
            for c in comissoes
            if c["payload"]["registro"] == "reuniao"
            and date.fromisoformat(c["payload"]["dia"]) >= limite
        ),
        key=lambda r: r["dia"],
        reverse=True,
    )
    vigentes = _comissoes_vigentes(lista, paginas)
    cartoes = [
        _cartao(c, paginas[c["url"]], reunioes, hoje) for c in vigentes if c["url"] in paginas
    ]
    so_nome = [
        {"nome": c["nome"], "tipo": NOME_DO_TIPO.get(c["tipo"], c["tipo"]), "url": c["url"]}
        for c in vigentes
        if c["url"] not in paginas
    ]
    pessoas = _vereadores(vereadores, cartoes, reunioes, leis)
    return {
        "comissoes": cartoes,
        "outras_comissoes": so_nome,
        "vereadores": pessoas,
        "pautas_desde": reunioes[-1]["dia"] if reunioes else None,
        "resumo": _resumo(cartoes, pessoas, hoje),
    }


def _comissoes_vigentes(lista: dict | None, paginas: dict[str, dict]) -> list[dict]:
    """As que estão na lista de hoje; sem a lista, as páginas que já foram lidas."""
    if lista:
        todas = lista["permanentes"] + lista["temporarias"]
    else:
        todas = [{k: p[k] for k in ("nome", "tipo", "url")} for p in paginas.values()]
    return sorted(
        todas, key=lambda c: (c["tipo"] != "permanente", ORDEM_DOS_TIPOS.get(c["tipo"], 9))
    )


def _cartao(resumo: dict, pagina: dict, reunioes: list[dict], hoje: date) -> dict[str, Any]:
    dados = {**pagina, **resumo}
    desde = (hoje - timedelta(days=DIAS_DE_RESUMO)).isoformat()
    passadas = [r for r in dados["anteriores"] if r["dia"] >= desde and not r["cancelada"]]
    pauta = next((r for r in reunioes if r["comissao_url"] == resumo["url"] and r["itens"]), None)
    return {
        "id": dados["url"].rstrip("/").rsplit("/", 1)[-1],
        "nome": nome_curto(dados["nome"], dados["tipo"]),
        "tipo": NOME_DO_TIPO.get(dados["tipo"], dados["tipo"]),
        "permanente": dados["tipo"] == "permanente",
        "url": dados["url"],
        "assuntos": dados.get("assuntos") or [],
        "reuniao_fixa": dados.get("reuniao_fixa"),
        "prazo": dados.get("prazo"),
        "membros": [{**m, "id": ancora(m["nome"])} for m in dados["membros"]],
        "proximas": [r for r in dados["proximas"] if not r["cancelada"]][:3],
        "ultimas": dados["anteriores"][:4],
        "no_mes": {
            "reunioes": sum(not _visita(r) for r in passadas),
            "visitas": sum(_visita(r) for r in passadas),
            "audiencias": sum(bool(r["finalidade"]) and not _visita(r) for r in passadas),
        },
        "pauta": _pauta(pauta) if pauta else None,
    }


def nome_curto(nome: str, tipo: str) -> str:
    """ "Requerimento 1006/2026 - CPI - Educação" → "CPI: Educação"; o requerimento que criou a
    comissão temporária fica no site da Câmara."""
    resto = re.sub(r"^Requerimento \d+/\d{4}\s*-\s*", "", nome)
    resto = re.sub(r"^CPI\s*-\s*", "", resto)
    prefixo = {"cpi": "CPI", "estudo": "Estudo", "processante": "Processante"}.get(tipo)
    return f"{prefixo}: {resto}" if prefixo else resto


def _visita(reuniao: dict) -> bool:
    return reuniao["titulo"].lower().startswith("visita")


def _pauta(reuniao: dict) -> dict[str, Any]:
    return {
        "dia": reuniao["dia"],
        "titulo": reuniao["titulo"],
        "url": reuniao["url"],
        "documento": reuniao["documento"],
        "situacao": reuniao.get("situacao"),
        "audiencia": reuniao.get("audiencia") or reuniao.get("finalidade"),
        "itens": [preparar_item(i) for i in reuniao["itens"]],
    }


def _vereadores(
    linhas: list[dict], cartoes: list[dict], reunioes: list[dict], leis: list[dict]
) -> list[dict[str, Any]]:
    if not linhas:
        return []
    lista = max(linhas, key=lambda linha: linha["payload"]["lido_em"])["payload"]["vereadores"]
    textos = _textos(reunioes, leis)
    pessoas = []
    for v in lista:
        eu = chave(v["nome"])
        assina = [t for t in textos if eu in t["chaves_autores"]]
        relata = [t for t in textos if t["chave_relator"] == eu]
        pessoas.append(
            {
                "id": ancora(v["nome"]),
                "nome": v["nome"],
                "url": v["url"],
                "partido": v["partido"],
                "bloco": v["bloco"],
                "liderancas": v["liderancas"],
                "foto": v["foto"],
                "credito": CREDITO_DA_FOTO,
                "comissoes": [
                    {
                        "id": c["id"],
                        "nome": c["nome"],
                        "tipo": c["tipo"],
                        "cargo": m["cargo"],
                        "suplente": m["suplente"],
                    }
                    for c in cartoes
                    for m in c["membros"]
                    if chave(m["nome"]) == eu
                ],
                "conta": {
                    "projetos": sum(t["projeto"] for t in assina),
                    "requerimentos": sum(not t["projeto"] and not t["lei"] for t in assina),
                    "leis": sum(t["lei"] for t in assina),
                    "relatorias": len(relata),
                },
                "recentes": [_publico(t) for t in assina[:RECENTES_POR_VEREADOR]],
            }
        )
    return pessoas


def _textos(reunioes: list[dict], leis: list[dict]) -> list[dict[str, Any]]:
    """Cada projeto, requerimento ou lei uma vez só, com a notícia mais nova dele."""
    textos: dict[str, dict] = {}
    for reuniao in reunioes:  # da mais nova para a mais velha
        for item in reuniao["itens"]:
            pronto = preparar_item(item)
            textos.setdefault(
                pronto["rotulo"],
                {
                    **pronto,
                    "data": reuniao["dia"],
                    "onde": reuniao["comissao"],
                    "url": reuniao["url"],
                    "lei": False,
                    "chaves_autores": {chave(a) for a in pronto["autores"]},
                    "chave_relator": chave(pronto["relator"]) if pronto["relator"] else None,
                },
            )
    for linha in sorted(leis, key=lambda linha: linha["payload"]["data"], reverse=True):
        dados = linha["payload"]
        nome = rotulo(dados)
        anterior = textos.get(nome)
        if anterior and anterior["data"] >= dados["data"]:
            continue
        virou_lei = dados["sigla"] in ("LEI", "ELO")
        textos[nome] = {
            "rotulo": nome,
            "selo": dados["sigla"],
            "projeto": dados["sigla"] in PROJETOS,
            "texto": dados["ementa"],
            "solicitacao": None,
            "turno": None,
            "autores": _nomes(dados["autores"]),
            "relator": None,
            "resultado": dados.get("situacao"),
            "data": dados["data"],
            "onde": "Plenário" if dados["sigla"] in PROJETOS else None,
            "url": linha["url"],
            "lei": virou_lei,
            "chaves_autores": {chave(a["nome"]) for a in dados["autores"]},
            "chave_relator": None,
        }
    return sorted(textos.values(), key=lambda t: t["data"], reverse=True)


def _publico(texto: dict) -> dict:
    return {k: v for k, v in texto.items() if not k.startswith("chave")}


def _resumo(cartoes: list[dict], pessoas: list[dict], hoje: date) -> dict[str, Any]:
    partidos = Counter(p["partido"] for p in pessoas if p["partido"])
    return {
        "permanentes": sum(c["permanente"] for c in cartoes),
        "temporarias": sum(not c["permanente"] for c in cartoes),
        "cpis": sum(c["tipo"] == "CPI" for c in cartoes),
        "reunioes_no_mes": sum(c["no_mes"]["reunioes"] for c in cartoes),
        "audiencias_no_mes": sum(c["no_mes"]["audiencias"] for c in cartoes),
        "visitas_no_mes": sum(c["no_mes"]["visitas"] for c in cartoes),
        "proxima": _proxima(cartoes, hoje),
        "partidos": [{"sigla": s, "n": n} for s, n in partidos.most_common()],
    }


def _proxima(cartoes: list[dict], hoje: date) -> dict | None:
    proximas = [
        {**r, "comissao": c["nome"], "comissao_id": c["id"]}
        for c in cartoes
        for r in c["proximas"]
        if r["dia"] >= hoje.isoformat()
    ]
    return min(proximas, key=lambda r: r["dia"], default=None)


def partidos_por_nome(pessoas: list[dict]) -> dict[str, str]:
    """Para completar a autoria das leis de BH, que vem sem partido."""
    return {chave(p["nome"]): p["partido"] for p in pessoas if p["partido"]}


def com_partido(autores: list[dict], partidos: dict[str, str]) -> list[dict]:
    return [
        {**a, "partido": a["partido"] or partidos.get(chave(a["nome"]))}
        if a.get("parlamentar")
        else a
        for a in autores
    ]
