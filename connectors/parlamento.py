"""O que as casas legislativas de Minas e do Brasil têm em comum: quem está em exercício e as
comissões, no mesmo formato para as três (Assembleia, Câmara dos Deputados e Senado).

Cada casa tem o seu conector (`almg_composicao`, `camara_composicao`, `senado_composicao`); todos
gravam um registro só, com a lista inteira, e o banco descarta o que não mudou. O formato segue o
dos vereadores de BH (`cmbh_vereadores`), para o site desenhar as quatro casas com os mesmos
componentes.

São agentes públicos (princípio 7): entram o nome parlamentar, o partido, a UF, o gênero, a foto
oficial, os cargos e as comissões. Telefone, e-mail, endereço e data de nascimento ficam no site
de cada casa.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal

from connectors.base import Item, RawItem
from connectors.leis import BRASILIA, RespostaInesperada

Genero = Literal["feminino", "masculino"]


@dataclass(frozen=True)
class Casa:
    id: str
    nome: str
    cadeiras: int
    # O nome de quem senta lá, no singular e no plural.
    membro: tuple[str, str]


CASAS = {
    "almg": Casa("almg", "Assembleia de Minas", 77, ("deputado estadual", "deputados estaduais")),
    "camara": Casa(
        "camara", "Câmara dos Deputados", 513, ("deputado federal", "deputados federais")
    ),
    "senado": Casa("senado", "Senado", 81, ("senador", "senadores")),
}

# Uma vaga aberta (morte, cassação, posse no Executivo) some da lista até o suplente assumir.
# Menos que isso é lista pela metade.
FOLGA = 0.95


def parlamentar(
    id: str | int,
    nome: str,
    partido: str | None,
    uf: str | None,
    genero: Genero | None,
    foto: str | None,
    url: str,
    condicao: Literal["titular", "suplente"] | None = None,
    desde: str | None = None,
    bloco: str | None = None,
    liderancas: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "id": str(id),
        "nome": " ".join(nome.split()),
        "partido": partido or None,
        "uf": uf,
        "genero": genero,
        "foto": foto,
        "url": url,
        "condicao": condicao,
        "desde": desde,
        "bloco": bloco,
        "liderancas": liderancas or [],
    }


def membro(
    id: str | int | None, nome: str, partido: str | None, cargo: str | None, suplente: bool
) -> dict[str, Any]:
    """Quem está numa comissão; `id` é o da casa, para achar a pessoa na lista."""
    return {
        "id": str(id) if id is not None else None,
        "nome": " ".join(nome.split()),
        "partido": partido or None,
        "cargo": cargo,
        "suplente": suplente,
    }


def comissao(
    id: str | int,
    sigla: str | None,
    nome: str,
    tipo: str,
    url: str,
    membros: list[dict[str, Any]],
) -> dict[str, Any]:
    """`tipo`: permanente, cpi, especial ou mista."""
    return {
        "id": str(id),
        "sigla": sigla,
        "nome": " ".join(nome.split()),
        "tipo": tipo,
        "url": url,
        "membros": membros,
    }


def conferir(casa: Casa, parlamentares: list[dict]) -> None:
    n = len(parlamentares)
    if n < casa.cadeiras * FOLGA or n > casa.cadeiras:
        raise RespostaInesperada(f"{casa.nome}: a lista veio com {n} nomes, e são {casa.cadeiras}")
    ids = [p["id"] for p in parlamentares]
    if len(set(ids)) != n:
        raise RespostaInesperada(f"{casa.nome}: há nomes repetidos na lista")


def registro(
    fonte: str, casa: Casa, url: str, parlamentares: list[dict], comissoes: list[dict]
) -> RawItem:
    conferir(casa, parlamentares)
    if not comissoes:
        raise RespostaInesperada(f"{casa.nome}: nenhuma comissão")
    payload = {
        "casa": casa.id,
        "lido_em": datetime.now(BRASILIA).date().isoformat(),
        "parlamentares": sorted(parlamentares, key=lambda p: p["nome"]),
        "comissoes": comissoes,
    }
    return RawItem(source_id=fonte, url=url, payload=payload)


def item(raw: RawItem) -> list[Item]:
    casa = CASAS[raw.payload["casa"]]
    return [
        Item(
            source_id=raw.source_id,
            tipo="indicador",
            titulo=f"{casa.nome}: {len(raw.payload['parlamentares'])} {casa.membro[1]}",
            url=raw.url,
        )
    ]
