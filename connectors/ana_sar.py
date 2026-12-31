"""Volume dos reservatórios do Sistema Paraopeba, que abastece a Grande BH, pela ANA.

O Sistema de Acompanhamento de Reservatórios (SAR) devolve, de cada um, o volume dia a dia de
uns quatro anos, em milhões de m³. Os últimos dias vêm como "NaN" até a medição chegar.

A porcentagem sai como a Copasa publica: volume sobre a capacidade, no máximo 100% (cheio, o
reservatório verte), e o sistema é a soma dos três. Em 28/12/2026, as duas contas deram 81,3%.
"""

import json
from datetime import date, datetime
from math import isfinite
from typing import Any

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado

PAGINA = "https://www.ana.gov.br/sar/outros-sistemas-hidricos/paraopeba"
API = "https://www.ana.gov.br/sar/restportal/api/retornaGrafico?codigo={}"
SISTEMA = "Sistema Paraopeba"
RESERVATORIOS = {50001: "Rio Manso", 50002: "Vargem das Flores", 50003: "Serra Azul"}


class SerieMudou(Exception):
    """A ANA respondeu, mas sem a série de sempre."""


class ConectorAnaSar:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: a série vem inteira, e só interessam o nível de agora e o de um ano.
        series = {}
        for codigo, nome in RESERVATORIOS.items():
            dados = json.loads(self._cliente.obter(API.format(codigo)))
            if (dados.get("nomeReservatorio") or "").upper() != nome.upper():
                raise SerieMudou(f"O código {codigo} não é mais o de {nome}")
            series[nome] = ler_serie(dados)
        payload = {"indicador": "reservatorios", **resumir(series)}
        return [RawItem(source_id=self.name, url=PAGINA, payload=payload)]

    def parse(self, raw: RawItem) -> list[Item]:
        return [
            Item(
                source_id=raw.source_id,
                tipo="indicador",
                titulo="Nível dos reservatórios do Sistema Paraopeba",
                url=raw.url,
            )
        ]


def ler_serie(dados: dict[str, Any]) -> dict[str, Any]:
    """A capacidade e o volume de cada dia medido. `serie1` é o primeiro ano de `listaAno`."""
    capacidade = float(dados.get("capacidade") or 0)
    if capacidade <= 0:
        raise SerieMudou(f"{dados.get('nomeReservatorio')} veio sem a capacidade")
    volumes = {}
    for n, ano in enumerate(dados.get("listaAno") or [], start=1):
        for medida in dados.get(f"serie{n}") or []:
            volume = float(medida["volume"])
            if isfinite(volume):
                volumes[f"{ano}-{medida['data']}"] = volume
    if not volumes:
        raise SerieMudou(f"{dados.get('nomeReservatorio')} veio sem nenhuma medição")
    return {"capacidade": capacidade, "volumes": volumes}


def niveis(series: dict[str, dict[str, Any]], dia: str) -> dict[str, float]:
    """O nível de cada reservatório e o do sistema no dia, em %."""
    guardado = {n: min(s["volumes"][dia], s["capacidade"]) for n, s in series.items()}
    total = sum(s["capacidade"] for s in series.values())
    return {
        SISTEMA: round(100 * sum(guardado.values()) / total, 1),
        **{n: round(100 * v / series[n]["capacidade"], 1) for n, v in guardado.items()},
    }


def resumir(series: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """O último dia em que os três foram medidos e o mesmo dia do ano anterior, se houver."""
    dias = set.intersection(*(set(s["volumes"]) for s in series.values()))
    if not dias:
        raise SerieMudou("Nenhum dia com os três reservatórios medidos")
    dia = max(dias)
    resumo: dict[str, Any] = {"dia": dia, "niveis": niveis(series, dia)}
    antes = um_ano_antes(date.fromisoformat(dia)).isoformat()
    if antes in dias:
        resumo["ha_um_ano"] = {"dia": antes, "niveis": niveis(series, antes)}
    return resumo


def um_ano_antes(dia: date) -> date:
    return dia.replace(year=dia.year - 1, day=min(dia.day, 28) if dia.month == 2 else dia.day)
