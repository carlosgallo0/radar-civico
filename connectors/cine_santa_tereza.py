"""Sessões do Cine Santa Tereza, o cinema público e gratuito da Prefeitura de BH.

A programação do mês é um texto corrido: "16/12, quarta, 16h30", o título e, entre parênteses, a
ficha do filme.
"""

import re
from collections.abc import Iterator
from datetime import date, datetime, timedelta, timezone
from itertools import zip_longest
from urllib.parse import urlencode

from connectors.base import Item, RawItem
from connectors.cineart import CartazMudou
from connectors.datas import completar_data
from connectors.feeds import texto_limpo
from connectors.http import ClienteEducado

PAGINA = "https://prefeitura.pbh.gov.br/fundacao-municipal-de-cultura/cinema/cinesantatereza"
BRASILIA = timezone(timedelta(hours=-3))

_SESSAO = re.compile(
    r"\b(\d{1,2})/(\d{1,2}),\s*(?:segunda|terça|quarta|quinta|sexta|sábado|domingo)(?:-feira)?,"
    r"\s*(\d{1,2})h(\d{2})?",
    re.I,
)
# "(Tim Burton | EUA | 1990 | Fantasia | 105 min | Legendado)"
_FICHA = re.compile(r"\([^()]*\|[^()]*\bmin\b[^()]*\)")
# Às vezes a página troca a barra por um "l" solto.
_BARRA = re.compile(r"\||\sl\s")


class ConectorCineSantaTereza:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: a página tem a programação do mês.
        pagina = self._cliente.obter(PAGINA).decode("utf-8", "replace")
        sessoes = list(ler_sessoes(pagina, datetime.now(BRASILIA).date()))
        if not sessoes:
            raise CartazMudou("Nenhuma sessão na programação")
        return [
            RawItem(
                source_id=self.name,
                # As sessões não têm página própria: o endereço só precisa ser único.
                url=f"{PAGINA}?{urlencode({'sessao': s['inicio'] + '-' + s['hora']})}",
                payload=s,
            )
            for s in sessoes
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


def ler_sessoes(pagina: str, hoje: date) -> Iterator[dict]:
    texto = _linhas(pagina)
    achados = list(_SESSAO.finditer(texto))
    for achado, proximo in zip_longest(achados, achados[1:]):
        trecho = texto[achado.end() : proximo.start() if proximo else None]
        fichas = list(_FICHA.finditer(trecho))
        dia = completar_data(int(achado[1]), int(achado[2]), None, hoje)
        if not fichas or not dia:
            continue
        # O título é a última linha antes da ficha: antes dela pode vir "Sessão de abertura".
        titulo = trecho[: fichas[0].start()].strip().split("\n")[-1].strip(" -–")
        if not titulo:
            continue
        outros = len(fichas) - 1
        ano = re.search(r"\b(?:19|20)\d\d\b", fichas[0][0])
        yield {
            "titulo": titulo + (f" e mais {outros}" if outros else ""),
            "descricao": None,
            "inicio": dia.isoformat(),
            "fim": dia.isoformat(),
            "hora": f"{int(achado[3]):02d}:{achado[4] or '00'}",
            "local": "Cine Santa Tereza",
            "formato": "cinema",
            "tipo": "audiovisual",
            "gratis": True,
            "ano": int(ano[0]) if ano else None,
            "titulo_original": _titulo_original(fichas[0][0]),
        }


def _titulo_original(ficha: str) -> str | None:
    """Só os estrangeiros trazem, antes da direção: "(Home Alone | Chris Columbus | EUA | 1990"."""
    campos = [campo.strip() for campo in _BARRA.split(ficha.strip("()"))]
    ano = next((i for i, c in enumerate(campos) if re.fullmatch(r"(?:19|20)\d\d", c)), None)
    return (campos[0] or None) if ano == 3 else None


def _linhas(pagina: str) -> str:
    """O texto da página, com uma linha para cada bloco."""
    com_quebras = re.sub(r"(?i)<(?:br|/p|/div|/li|/h\d)\b[^>]*>", "\n", re.sub(r"\s+", " ", pagina))
    linhas = (texto_limpo(linha) for linha in com_quebras.split("\n"))
    return "\n".join(linha for linha in linhas if linha)
