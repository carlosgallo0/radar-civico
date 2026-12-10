"""O que está em cartaz no Palácio das Artes (Fundação Clóvis Salgado).

As datas quase sempre estão só na imagem; quando aparecem também no texto, são lidas de lá. Um
evento vale enquanto continuar na página de programação.
"""

import json
import re
from datetime import date, datetime, timedelta, timezone

from connectors.base import Item, RawItem
from connectors.datas import proximas_datas
from connectors.feeds import texto_limpo
from connectors.http import ClienteEducado

SITE = "https://fcs.mg.gov.br"
BRASILIA = timezone(timedelta(hours=-3))
# Avisos e notícias da casa ficam na mesma página, só com estas categorias.
NAO_SAO_EVENTOS = {"destaque", "outros"}

_EVENTO = re.compile(r"\bpost-(\d+) evento [^\"]*")
_CATEGORIA = re.compile(r"categoria_evento-([\w-]+)")


class ProgramacaoMudou(Exception):
    """A página respondeu, mas sem eventos legíveis: provavelmente mudou de formato."""


class ConectorPalacioArtes:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: interessa o que está na programação agora.
        pagina = self._cliente.obter(f"{SITE}/programacao/").decode("utf-8", "replace")
        categorias = ler_programacao(pagina)
        if not categorias:
            raise ProgramacaoMudou("Nenhum evento na programação")
        numeros = ",".join(sorted(categorias))
        endereco = f"{SITE}/wp-json/wp/v2/evento?include={numeros}&per_page=100"
        eventos = json.loads(self._cliente.obter(f"{endereco}&_fields=id,title,link,content"))
        if not eventos:
            raise ProgramacaoMudou("A programação veio sem títulos")
        # O dia faz o evento ser gravado de novo enquanto continuar na programação.
        hoje = datetime.now(BRASILIA).date()
        return [
            RawItem(
                source_id=self.name,
                url=e["link"],
                payload={
                    "titulo": texto_limpo(e["title"]["rendered"]),
                    "categorias": categorias[str(e["id"])],
                    "visto": hoje.isoformat(),
                    **_quando(e["content"]["rendered"], hoje),
                },
            )
            for e in eventos
        ]

    def parse(self, raw: RawItem) -> list[Item]:
        return [
            Item(
                source_id=raw.source_id,
                tipo="evento",
                titulo=raw.payload["titulo"],
                linha_fina=None,
                url=raw.url,
            )
        ]


def _quando(conteudo: str, hoje: date) -> dict[str, str | None]:
    datas = proximas_datas(texto_limpo(conteudo) or "", hoje)
    if not datas:
        return {"inicio": None, "fim": None, "hora": None}
    inicio, fim, hora = datas
    return {"inicio": inicio.isoformat(), "fim": fim.isoformat(), "hora": hora}


def ler_programacao(pagina: str) -> dict[str, list[str]]:
    """Número do evento → categorias dele."""
    eventos = {}
    for achado in _EVENTO.finditer(pagina):
        categorias = _CATEGORIA.findall(achado[0])
        if set(categorias) - NAO_SAO_EVENTOS:
            eventos[achado[1]] = categorias
    return eventos
