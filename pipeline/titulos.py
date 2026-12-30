"""O título curto e os épicos de cada lei, escritos à mão em `docs/leis_titulos.yaml`.

A ementa é texto jurídico e longa demais para a lista; o título diz em poucas palavras o que o
texto faz. Por enquanto é escrito à mão; depois, o Haiku assume (backlog). Os épicos escritos
aqui substituem os das palavras-chave, que erram muito em ementa.
"""

from functools import cache
from pathlib import Path
from typing import Any

import yaml

TITULOS = Path(__file__).parent.parent / "docs" / "leis_titulos.yaml"


def ler(caminho: Path = TITULOS) -> dict[tuple[str, str], dict[str, Any]]:
    """Por lugar e rótulo: {"titulo": ..., "epicos": [...]}."""
    dados = yaml.safe_load(caminho.read_text(encoding="utf-8")) or {}
    return {
        (lugar, rotulo): escrito
        for lugar, textos in dados.items()
        for rotulo, escrito in (textos or {}).items()
    }


@cache
def titulos() -> dict[tuple[str, str], dict[str, Any]]:
    return ler()


def epicos_escritos(marcas: list[str]) -> list[dict[str, Any]]:
    """["direito_a_cidade/seguranca", "redes_humanas"] → o formato de `epicos.marcar`."""
    achados: dict[str, dict[str, Any]] = {}
    for marca in marcas:
        epico, _, subtema = marca.partition("/")
        e = achados.setdefault(epico, {"epico": epico, "peso": 1.0, "subtemas": {}})
        if subtema:
            e["subtemas"][subtema] = 1.0
    return list(achados.values())


def aplicar(lei: dict[str, Any], escritos: dict | None = None) -> dict[str, Any]:
    """A lei com o título curto (ou None) e, se houver, os épicos escritos à mão."""
    escrito = (titulos() if escritos is None else escritos).get((lei["lugar"], lei["rotulo"]))
    if not escrito:
        return {**lei, "titulo": None}
    epicos = epicos_escritos(escrito["epicos"]) if "epicos" in escrito else lei["epicos"]
    return {**lei, "titulo": escrito["titulo"], "epicos": epicos}
