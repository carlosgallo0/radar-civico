"""Os premiados com o Nobel, pela API oficial (dados livres, CC0)."""

import json
from datetime import UTC, datetime

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado

API = "https://api.nobelprize.org/2.1/nobelPrizes?nobelPrizeYear={ano}"
PAGINA = "https://www.nobelprize.org/prizes/{categoria}/{ano}/summary/"

# Nome da categoria na API → (como aparece no endereço da página, em português)
CATEGORIAS = {
    "Literature": ("literature", "Literatura"),
    "Peace": ("peace", "Paz"),
    "Physics": ("physics", "Física"),
    "Chemistry": ("chemistry", "Química"),
    "Physiology or Medicine": ("medicine", "Medicina"),
    "Economic Sciences": ("economic-sciences", "Economia"),
}


class NobelMudou(Exception):
    """A API respondeu, mas sem premiados legíveis: provavelmente mudou de formato."""


class ConectorNobel:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: é um prêmio por ano. Até outubro, valem os do ano anterior.
        ano = datetime.now(UTC).year
        premios = self._premios(ano) or self._premios(ano - 1)
        if not premios:
            raise NobelMudou(f"Nenhum premiado em {ano} nem em {ano - 1}")
        return premios

    def parse(self, raw: RawItem) -> list[Item]:
        p = raw.payload
        return [
            Item(
                source_id=raw.source_id,
                tipo="indicador",
                titulo=f"Nobel de {p['categoria']} {p['ano']}: {', '.join(p['premiados'])}",
                url=raw.url,
            )
        ]

    def _premios(self, ano: int) -> list[RawItem]:
        dados = json.loads(self._cliente.obter(API.format(ano=ano)))
        return [
            RawItem(source_id=self.name, url=url, payload=payload)
            for url, payload in ler_premios(dados)
        ]


def ler_premios(dados: dict) -> list[tuple[str, dict]]:
    premios = []
    for premio in dados["nobelPrizes"]:
        endereco, categoria = CATEGORIAS[premio["category"]["en"]]
        # Organizações têm `orgName` no lugar de `knownName`. Sem premiados: ano em que não houve.
        premiados = [
            (p.get("knownName") or p["orgName"])["en"] for p in premio.get("laureates", [])
        ]
        if premiados:
            ano = int(premio["awardYear"])
            url = PAGINA.format(categoria=endereco, ano=ano)
            premios.append((url, {"ano": ano, "categoria": categoria, "premiados": premiados}))
    return premios
