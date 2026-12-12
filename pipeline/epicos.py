"""Marca épicos e subtemas por palavras-chave, a partir de `docs/taxonomia.yaml`.

Épico é etiqueta, não gaveta: um item pode ter vários, ou nenhum. É a primeira fase, sem custo,
até o Haiku assumir ([ADR 0012](../docs/decisoes/0012-epicos-por-palavras-chave.md)).
"""

import re
import unicodedata
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

import yaml

TAXONOMIA = Path(__file__).parent.parent / "docs" / "taxonomia.yaml"

# A palavra no título pesa mais que a palavra só na linha fina.
PESO_TITULO = 1.0
PESO_LINHA_FINA = 0.5


def normalizar(texto: str) -> str:
    """Minúsculas, sem acento, só letras e números separados por um espaço.

    "Sexta-feira" vira "sextafeira", para não passar por "feira".
    """
    texto = re.sub(r"-feira\b", "feira", texto, flags=re.IGNORECASE)
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^\w*]+", " ", sem_acento.lower()).replace("_", " ").split())


def _padrao_da_palavra(palavra: str) -> str:
    partes = normalizar(palavra).split()
    return r"\s+".join(
        re.escape(p[:-1]) + r"\w*" if p.endswith("*") else re.escape(p) for p in partes
    )


def _juntar(padroes: list[str], flags: int = 0) -> re.Pattern | None:
    if not padroes:
        return None
    return re.compile(r"(?<!\w)(?:" + "|".join(padroes) + r")(?!\w)", flags)


@dataclass(frozen=True)
class Subtema:
    id: str
    epico: str
    palavras: re.Pattern | None
    siglas: re.Pattern | None

    def acha(self, texto: str, normalizado: str) -> bool:
        return bool(
            (self.palavras and self.palavras.search(normalizado))
            or (self.siglas and self.siglas.search(texto))
        )


@dataclass(frozen=True)
class Taxonomia:
    eixos: list[dict[str, Any]]
    epicos: list[dict[str, Any]]
    subtemas: list[Subtema]


def ler(caminho: Path = TAXONOMIA) -> Taxonomia:
    dados = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    subtemas = [
        Subtema(
            id=s["id"],
            epico=e["id"],
            palavras=_juntar([_padrao_da_palavra(p) for p in s.get("palavras") or []]),
            siglas=_juntar([re.escape(g) for g in s.get("siglas") or []]),
        )
        for e in dados["epicos"]
        for s in e["subtemas"]
    ]
    return Taxonomia(eixos=dados["eixos"], epicos=dados["epicos"], subtemas=subtemas)


@cache
def taxonomia() -> Taxonomia:
    return ler()


def marcar(titulo: str, linha_fina: str | None = None, tax: Taxonomia | None = None) -> list[dict]:
    """Os épicos do item, na ordem da taxonomia, cada um com peso e subtemas.

    >>> marcar("Greve de ônibus para BH")  # doctest: +SKIP
    [{'epico': 'direito_a_cidade', 'peso': 1.0, 'subtemas': {'mobilidade': 1.0}},
     {'epico': 'ia_trabalho', 'peso': 1.0, 'subtemas': {'emprego_renda': 1.0}}]
    """
    tax = tax or taxonomia()
    linha_fina = linha_fina or ""
    titulo_normal, linha_fina_normal = normalizar(titulo), normalizar(linha_fina)
    achados: dict[str, dict[str, Any]] = {}
    for sub in tax.subtemas:
        if sub.acha(titulo, titulo_normal):
            peso = PESO_TITULO
        elif sub.acha(linha_fina, linha_fina_normal):
            peso = PESO_LINHA_FINA
        else:
            continue
        epico = achados.setdefault(sub.epico, {"epico": sub.epico, "peso": 0.0, "subtemas": {}})
        epico["peso"] = max(epico["peso"], peso)
        epico["subtemas"][sub.id] = peso
    return list(achados.values())
