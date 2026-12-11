"""Emendas Pix: quem mandou, quem recebeu e para quê, em BH, em Minas e no Brasil."""

import re
import unicodedata
from collections import defaultdict
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

BH = "18715383000140"  # CNPJ da Prefeitura
PARTES_A_MOSTRAR = 4
LINHAS_A_MOSTRAR = 30

ESTADOS = {
    "AC": "Acre", "AL": "Alagoas", "AM": "Amazonas", "AP": "Amapá", "BA": "Bahia",
    "CE": "Ceará", "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás",
    "MA": "Maranhão", "MG": "Minas Gerais", "MS": "Mato Grosso do Sul", "MT": "Mato Grosso",
    "PA": "Pará", "PB": "Paraíba", "PE": "Pernambuco", "PI": "Piauí", "PR": "Paraná",
    "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte", "RO": "Rondônia", "RR": "Roraima",
    "RS": "Rio Grande do Sul", "SC": "Santa Catarina", "SE": "Sergipe", "SP": "São Paulo",
    "TO": "Tocantins",
}  # fmt: skip


def _chave(nome: str) -> str:
    sem_acento = unicodedata.normalize("NFD", nome).encode("ascii", "ignore").decode()
    return " ".join(re.findall(r"[A-Z0-9]+", sem_acento.upper()))


# A fonte escreve sem acento. Aqui, as cidades que têm acento ou hífen (lista do Tesouro).
_CIDADES = {
    (uf, _chave(nome)): nome
    for uf, nome in (
        linha.split(";")
        for linha in (Path(__file__).parent / "municipios.txt")
        .read_text(encoding="utf-8")
        .splitlines()
    )
}
_MINUSCULAS = {"de", "da", "do", "das", "dos", "e"}

Emenda = dict[str, Any]


def preparar(linhas: list[dict[str, Any]]) -> dict[str, Any]:
    """Uma entrada por instância, do ano mais recente."""
    if not linhas:
        return {}
    dados = max((linha["payload"] for linha in linhas), key=lambda p: p["ano"])
    todas = dados["emendas"]
    recortes = {
        "bh": [e for e in todas if e["cnpj"] == BH],
        "mg": [e for e in todas if e["uf"] == "MG"],
        "br": todas,
    }
    return {
        onde: {"ano": dados["ano"], **_resumir(onde, emendas)}
        for onde, emendas in recortes.items()
        if any(not e["impedida"] for e in emendas)
    }


def _resumir(onde: str, emendas: list[Emenda]) -> dict[str, Any]:
    valem = [e for e in emendas if not e["impedida"]]
    quem = {e["codigo"]: e["parlamentar"] for e in valem}
    mais_de_um_estado = onde == "br"

    def parlamentar(e: Emenda) -> str:
        return e["codigo"]

    def recebe(e: Emenda) -> str:
        nome = beneficiario(e["beneficiario"], e["uf"])
        return f"{nome} ({e['uf']})" if mais_de_um_estado and _e_cidade(e) else nome

    def destino(e: Emenda) -> str:
        return ESTADOS.get(e["uf"], e["uf"]) if mais_de_um_estado else recebe(e)

    return {
        "total": _soma(valem),
        "pago": sum(e["pago"] for e in valem),
        "impedido": _soma([e for e in emendas if e["impedida"]]),
        "quem": [
            {**barra, "nome": quem[barra["nome"]]}
            for barra in _barras(valem, parlamentar, area if onde == "bh" else recebe)
        ],
        # Em BH, quem recebe é sempre a Prefeitura.
        "destino": [] if onde == "bh" else _barras(valem, destino, lambda e: e["parlamentar"]),
        "areas": _barras(valem, area),
    }


def _barras(
    emendas: Iterable[Emenda],
    grupo: Callable[[Emenda], str],
    parte: Callable[[Emenda], str] | None = None,
) -> list[dict[str, Any]]:
    """Da maior para a menor; cada uma se abre pelas partes."""
    grupos: dict[str, list[Emenda]] = defaultdict(list)
    for e in emendas:
        grupos[grupo(e)].append(e)
    barras = [
        {"nome": nome, "valor": _soma(do_grupo), "partes": _partes(do_grupo, parte)}
        for nome, do_grupo in grupos.items()
    ]
    return sorted(barras, key=lambda b: -b["valor"])[:LINHAS_A_MOSTRAR]


def _partes(emendas: list[Emenda], parte: Callable[[Emenda], str] | None) -> list[dict[str, Any]]:
    if not parte:
        return []
    somas: dict[str, float] = defaultdict(float)
    for e in emendas:
        somas[parte(e)] += e["valor"]
    maiores = sorted(somas.items(), key=lambda s: -s[1])
    # Uma parte só também diz algo: é para lá que foi tudo.
    partes = [{"nome": nome, "valor": valor} for nome, valor in maiores[:PARTES_A_MOSTRAR]]
    if resto := maiores[PARTES_A_MOSTRAR:]:
        nome = "Mais 1" if len(resto) == 1 else f"Outros {len(resto)}"
        partes.append({"nome": nome, "valor": sum(valor for _, valor in resto)})
    return partes


def area(e: Emenda) -> str:
    """De "15-Urbanismo / 451-Infraestrutura Urbana" para "Urbanismo"."""
    texto = e["area"] or ""
    funcoes = {
        trecho.split(" / ")[0].split("-", 1)[-1].strip()
        for trecho in texto.split(" , ")
        if trecho.strip()
    }
    if not funcoes:
        return "Não informada"
    if len(funcoes) > 1:
        return "Mais de uma área"
    [funcao] = funcoes
    return funcao[:1] + funcao[1:].lower()


def beneficiario(nome: str, uf: str) -> str:
    """De "MUNICIPIO DE BELO HORIZONTE" para "Belo Horizonte"."""
    nome = " ".join(nome.split())
    maiusculo = nome.upper()
    if maiusculo.startswith("ESTADO D"):
        return "Governo " + _titulo(nome.split(" ", 1)[1])
    for prefixo in ("MUNICIPIO DE ", "MUNICÍPIO DE ", "PREFEITURA MUNICIPAL DE "):
        if maiusculo.startswith(prefixo):
            nome = nome[len(prefixo) :]
    return _CIDADES.get((uf, _chave(nome))) or _titulo(nome)


def _titulo(nome: str) -> str:
    return " ".join(p if p in _MINUSCULAS else p.capitalize() for p in nome.lower().split())


def _e_cidade(e: Emenda) -> bool:
    return not e["beneficiario"].upper().startswith("ESTADO D")


def _soma(emendas: Iterable[Emenda]) -> float:
    return sum(e["valor"] for e in emendas)
