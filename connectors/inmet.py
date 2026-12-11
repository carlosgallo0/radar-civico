"""Previsão do tempo em Belo Horizonte (INMET, o instituto oficial): hoje e mais 4 dias."""

import json
from datetime import UTC, datetime
from typing import Any

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado

BELO_HORIZONTE = "3106200"  # código do IBGE
URL = f"https://apiprevmet3.inmet.gov.br/previsao/{BELO_HORIZONTE}"

# Do mais ao menos grave: o primeiro que combinar vale.
_TEMPOS = (
    ("trovoada", ("trovoada", "tempestade", "granizo")),
    ("chuva", ("chuva", "chuvisco", "garoa", "pancada")),
    ("nublado", ("muitas nuvens", "nublado", "encoberto", "névoa", "nevoeiro")),
    ("parcial", ("nuvens",)),
)
_GRAVIDADE = ("trovoada", "chuva", "nublado", "parcial", "sol")


class PrevisaoMudou(Exception):
    """A resposta chegou, mas não tem previsão legível: provavelmente mudou de formato."""


class ConectorInmet:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: só interessa a previsão de agora.
        dias = ler_previsao(json.loads(self._cliente.obter(URL)))
        # A hora da leitura separa uma previsão da outra, mesmo quando ela volta a ser igual.
        lido_em = datetime.now(UTC).isoformat(timespec="minutes")
        return [RawItem(source_id=self.name, url=URL, payload={"lido_em": lido_em, "dias": dias})]

    def parse(self, raw: RawItem) -> list[Item]:
        return [
            Item(
                source_id=raw.source_id,
                tipo="indicador",
                titulo="Previsão do tempo em Belo Horizonte",
                url=raw.url,
            )
        ]


def ler_previsao(resposta: dict[str, Any]) -> list[dict[str, Any]]:
    dias = []
    for data, previsao in (resposta.get(BELO_HORIZONTE) or {}).items():
        # Os primeiros dias vêm por turno; os outros, inteiros. Do dia fica o turno mais grave.
        turnos = [previsao[t] for t in ("manha", "tarde", "noite") if t in previsao] or [previsao]
        try:
            pior = min(turnos, key=lambda t: _GRAVIDADE.index(tempo(t["resumo"])))
            dias.append(
                {
                    "dia": datetime.strptime(data, "%d/%m/%Y").date().isoformat(),
                    "maxima": max(int(t["temp_max"]) for t in turnos),
                    "minima": min(int(t["temp_min"]) for t in turnos),
                    "resumo": pior["resumo"],
                    "tempo": tempo(pior["resumo"]),
                }
            )
        except (KeyError, TypeError, ValueError, AttributeError) as erro:
            raise PrevisaoMudou(f"Previsão de {data} ilegível") from erro
    if not dias:
        raise PrevisaoMudou("Nenhum dia na previsão")
    return sorted(dias, key=lambda d: d["dia"])


def tempo(resumo: str) -> str:
    """Um de cinco desenhos: trovoada, chuva, nublado, parcial ou sol."""
    resumo = resumo.lower()
    return next((nome for nome, sinais in _TEMPOS if any(s in resumo for s in sinais)), "sol")
