"""Cidades que resolvem: o repertório de casos, a partir de `docs/casos.yaml`."""

from pathlib import Path
from typing import Any

import yaml

from pipeline import epicos

CASOS = Path(__file__).parent.parent / "docs" / "casos.yaml"
CAMPOS = (
    "id",
    "cidade",
    "pais",
    "quando",
    "titulo",
    "problema",
    "solucao",
    "epico",
    "fonte",
    "url",
)


def ler(caminho: Path = CASOS) -> list[dict[str, Any]]:
    """Lê os casos e confere: campos obrigatórios, ids únicos, épico e subtema da taxonomia."""
    casos = yaml.safe_load(caminho.read_text(encoding="utf-8"))["casos"]
    subtemas = {e["id"]: {s["id"] for s in e["subtemas"]} for e in epicos.para_o_site()}
    vistos: set[str] = set()
    for caso in casos:
        faltam = [c for c in CAMPOS if not caso.get(c)]
        if faltam:
            raise ValueError(f"caso {caso.get('id')}: faltam {faltam}")
        if caso["id"] in vistos:
            raise ValueError(f"caso repetido: {caso['id']}")
        vistos.add(caso["id"])
        if caso["epico"] not in subtemas:
            raise ValueError(f"caso {caso['id']}: épico {caso['epico']} não existe")
        if caso.get("subtema") and caso["subtema"] not in subtemas[caso["epico"]]:
            raise ValueError(f"caso {caso['id']}: subtema {caso['subtema']} fora do épico")
        for campo in ("resultado", "bh"):
            if bool(caso.get(campo)) != bool(caso.get(f"{campo}_url")):
                raise ValueError(f"caso {caso['id']}: {campo} e {campo}_url andam juntos")
        for link in ("url", "resultado_url", "bh_url"):
            if caso.get(link) and not caso[link].startswith("https://"):
                raise ValueError(f"caso {caso['id']}: {link} sem https")
    return casos


def para_o_site(caminho: Path = CASOS) -> list[dict[str, Any]]:
    """Os casos como o site usa, com o texto em uma linha só."""
    return [
        {c: " ".join(str(v).split()) for c, v in caso.items() if v is not None}
        for caso in ler(caminho)
    ]
