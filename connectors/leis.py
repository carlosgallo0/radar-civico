"""O que as casas legislativas têm em comum: todo projeto, lei ou decreto tem a mesma forma.

`payload` de um texto: sigla, numero, ano, ementa, resumo, autores, situacao, temas, data.
"""

import re
from datetime import UTC, date, datetime, time, timedelta, timezone
from typing import Any, Literal

from connectors.base import Item, RawItem, TipoItem
from connectors.feeds import texto_limpo

BRASILIA = timezone(timedelta(hours=-3))
SEM_EMENTA = "(sem ementa)"

Especie = Literal["projeto", "lei", "decreto"]

# sigla → (nome para gente, o que é)
ESPECIES: dict[str, tuple[str, Especie]] = {
    "PL": ("Projeto de lei", "projeto"),
    "PLC": ("Projeto de lei complementar", "projeto"),  # na Assembleia
    "PLP": ("Projeto de lei complementar", "projeto"),  # no Congresso
    "PEC": ("Proposta de emenda à Constituição", "projeto"),
    "MPV": ("Medida provisória", "projeto"),
    "LEI": ("Lei", "lei"),
    "LCP": ("Lei complementar", "lei"),
    "EMC": ("Emenda à Constituição", "lei"),
    "ELO": ("Emenda à Lei Orgânica", "lei"),
    "PELO": ("Proposta de emenda à Lei Orgânica", "projeto"),  # na Câmara de BH
    "PRE": ("Projeto de resolução", "projeto"),
    "DEC": ("Decreto", "decreto"),
}
_TIPOS: dict[Especie, TipoItem] = {
    "projeto": "proposicao",
    "lei": "lei",
    "decreto": "ato_oficial",
}
SITUACOES: dict[Especie, str] = {
    "projeto": "Apresentado",
    "lei": "Virou lei",
    "decreto": "Publicado",
}


class RespostaInesperada(Exception):
    """A fonte respondeu algo que não é a lista pedida: provavelmente mudou."""


def especie(sigla: str) -> Especie:
    return ESPECIES[sigla][1]


def rotulo(dados: dict[str, Any]) -> str:
    """Ex.: "Projeto de lei 6.344/2026"."""
    nome, _ = ESPECIES[dados["sigla"]]
    numero = f"{int(dados['numero']):,}".replace(",", ".")
    return f"{nome} {numero}/{dados['ano']}"


def montar_texto(
    *,
    sigla: str,
    numero: int | str,
    ano: int | str,
    ementa: str | None,
    data: date,
    autores: list[dict[str, Any]] | None = None,
    temas: list[str] | None = None,
) -> dict[str, Any]:
    """O payload de um texto, para as casas que não dizem a situação de cada um."""
    return {
        "sigla": sigla,
        "numero": str(numero),
        "ano": str(ano),
        "ementa": texto_limpo(ementa) or SEM_EMENTA,
        "resumo": None,
        "autores": autores or [],
        "situacao": SITUACOES[especie(sigla)],
        "temas": temas or [],
        "data": data.isoformat(),
    }


def ler_autor(texto: str) -> dict[str, Any]:
    """ "Senadora Fulana (PSB/MS)" → nome, partido e se é um parlamentar."""
    partes = re.fullmatch(r"(.+?)(?: \(([^()]+/[A-Z]{2})\))?", texto.strip())
    nome, partido = partes.groups() if partes else (texto.strip(), None)
    return {"nome": nome, "partido": partido, "parlamentar": eh_parlamentar(nome)}


def eh_parlamentar(nome: str) -> bool:
    return bool(re.match(r"(?:Deputad|Senador|Vereador)[oa]? ", nome))


def criar_item(raw: RawItem) -> Item:
    dados = raw.payload
    dia = date.fromisoformat(dados["data"])
    return Item(
        source_id=raw.source_id,
        tipo=_TIPOS[especie(dados["sigla"])],
        titulo=f"{rotulo(dados)}: {dados['ementa']}",
        linha_fina=dados["resumo"],
        url=raw.url,
        # A fonte só dá o dia; meio-dia em Brasília evita cair na véspera.
        publicado_em=datetime.combine(dia, time(12), BRASILIA).astimezone(UTC),
    )
