"""Dias de calor forte em BH: quantos dias chegaram a 32 °C na estação da Pampulha (INMET).

A API das estações pede chave; o portal de dados históricos, não. Ele publica um ZIP por ano,
com todas as estações automáticas do país (uns 90 MB), atualizado uma vez por mês. Do ZIP,
a conta dos dias quentes usa só a Pampulha (A521); o calendário do calor mostra também a máxima de
cada dia no Cercadinho (F501), no alto da cidade. Vêm o ano corrente e o anterior: o anterior fecha
no começo do ano, e os dois juntos dão a comparação com o mesmo período.
"""

import csv
import io
import zipfile
from collections import defaultdict
from datetime import date, datetime
from typing import Any

import httpx

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado
from connectors.leis import BRASILIA

PAGINA = "https://portal.inmet.gov.br/dadoshistoricos"
ENDERECO = "https://portal.inmet.gov.br/uploads/dadoshistoricos/{ano}.zip"
ESTACAO = "A521"  # Belo Horizonte, Pampulha
# As duas do calendário: a da baixada e a do alto.
ESTACOES = {"pampulha": ESTACAO, "cercadinho": "F501"}
CALOR = 32.0  # °C
TAMANHO_MAXIMO = 200 * 1024 * 1024
# Um dia só conta se a estação mediu a maior parte das horas dele.
HORAS_MINIMAS = 16
_COLUNA_DA_MAXIMA = "TEMPERATURA MÁXIMA NA HORA ANT. (AUT) (°C)"


class ArquivoMudou(Exception):
    """O ZIP chegou, mas sem a estação ou com colunas que não são as de sempre."""


class ConectorInmetHistorico:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: o arquivo do ano vem inteiro.
        hoje = datetime.now(BRASILIA).date()
        itens = []
        for ano in (hoje.year - 1, hoje.year):
            url = ENDERECO.format(ano=ano)
            try:
                conteudo = self._cliente.obter(url, maximo=TAMANHO_MAXIMO)
            except httpx.HTTPStatusError as erro:
                # Em janeiro, o arquivo do ano ainda não existe.
                if ano == hoje.year and erro.response.status_code == 404:
                    continue
                raise
            payload = {
                "indicador": "calor",
                "ano": ano,
                **contar(ler_estacao(conteudo)),
                "dias": dias_por_estacao(conteudo),
            }
            itens.append(RawItem(source_id=self.name, url=url, payload=payload))
        return itens

    def parse(self, raw: RawItem) -> list[Item]:
        return [
            Item(
                source_id=raw.source_id,
                tipo="indicador",
                titulo=f"Dias de calor forte na Pampulha em {raw.payload['ano']}",
                url=raw.url,
            )
        ]


def ler_estacao(conteudo: bytes, estacao: str = ESTACAO) -> list[dict[str, str]]:
    """As medições de hora em hora de uma estação, do ZIP do país inteiro."""
    with zipfile.ZipFile(io.BytesIO(conteudo)) as arquivo:
        nomes = [n for n in arquivo.namelist() if f"_{estacao}_" in n.upper()]
        if not nomes:
            raise ArquivoMudou(f"O ZIP não tem a estação {estacao}")
        linhas = arquivo.read(nomes[0]).decode("latin-1").splitlines()
    # Antes das medições vêm umas linhas sobre a estação; a primeira medição vem depois de "Data".
    comeco = next((i for i, linha in enumerate(linhas[:20]) if linha.startswith("Data;")), None)
    if comeco is None:
        raise ArquivoMudou("O arquivo da estação não tem o cabeçalho das medições")
    leitor = csv.DictReader(linhas[comeco:], delimiter=";")
    if _COLUNA_DA_MAXIMA not in (leitor.fieldnames or []):
        raise ArquivoMudou(f"O arquivo da estação não tem a coluna {_COLUNA_DA_MAXIMA!r}")
    return list(leitor)


def numero(texto: str | None) -> float | None:
    try:
        valor = float((texto or "").replace(",", "."))
    except ValueError:
        return None
    return valor if valor > -50 else None  # -9999 é medição que falhou


def maximas_por_dia(medicoes: list[dict[str, str]]) -> dict[date, float]:
    """A máxima de cada dia que a estação mediu quase inteiro."""
    por_dia: dict[date, list[float]] = defaultdict(list)
    for medicao in medicoes:
        valor = numero(medicao.get(_COLUNA_DA_MAXIMA))
        if valor is None:
            continue
        try:
            dia = date.fromisoformat(medicao["Data"].replace("/", "-"))
        except (KeyError, ValueError) as erro:
            raise ArquivoMudou(f"Data ilegível: {medicao.get('Data')!r}") from erro
        por_dia[dia].append(valor)
    return {dia: max(v) for dia, v in por_dia.items() if len(v) >= HORAS_MINIMAS}


def dias_por_estacao(conteudo: bytes) -> dict[str, dict[str, float]]:
    """Estação → {"MM-DD": máxima}. A que não veio no arquivo do ano fica de fora."""
    saida = {}
    for nome, codigo in ESTACOES.items():
        try:
            maximas = maximas_por_dia(ler_estacao(conteudo, codigo))
        except ArquivoMudou:
            if codigo == ESTACAO:
                raise
            continue
        saida[nome] = {f"{dia:%m-%d}": t for dia, t in sorted(maximas.items())}
    return saida


def contar(medicoes: list[dict[str, str]]) -> dict[str, Any]:
    """Os dias que chegaram a 32 °C ("MM-DD") e quantos dias foram medidos."""
    maximas = maximas_por_dia(medicoes)
    if not maximas:
        raise ArquivoMudou("Nenhum dia medido inteiro")
    return {
        "ate": max(maximas).isoformat(),
        "dias_medidos": len(maximas),
        "maxima": max(maximas.values()),
        "quentes": sorted(f"{d:%m-%d}" for d, t in maximas.items() if t >= CALOR),
    }
