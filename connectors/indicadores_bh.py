"""Indicadores que a Prefeitura de BH publica no portal de dados abertos, para o painel dos épicos.

Duas fontes, porque uma não pode derrubar a outra:

- `indicadores_bh`: as séries da cidade no arquivo dos Objetivos de Desenvolvimento Sustentável,
  atualizado uma vez por ano. O recorte por território é de quem desenha o mapa, não daqui.
- `rua_bh`: quantas pessoas em situação de rua estão no Cadastro Único, mês a mês. O arquivo tem
  uma linha por pessoa: só a coluna da regional é pedida, e só a contagem é guardada.

O portal não aceita SQL (403); a busca simples, com filtro e colunas escolhidas, sim.
"""

import json
import re
from collections import Counter
from datetime import datetime
from typing import Any
from urllib.parse import urlencode

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado

API = "https://ckan.pbh.gov.br/api/3/action"
PORTAL = "https://dados.pbh.gov.br/dataset"
ODS = "indicadores-dos-objetivos-de-desenvolvimento-sustentavel-ods"
RUA = "populacao-de-rua"
POR_PAGINA = 32_000

# Nome aqui → código no arquivo da Prefeitura, da cidade inteira.
SERIES = {
    "a_pe": "O11-I19",
    "bebes": "O03-I05",
    "cedo": "O03-I16",
    "cultura_a_pe": "O11-I21",
    "fome": "O02-I05",
    "ideb_iniciais": "O04-I01b",
    "ideb_finais": "O04-I02b",
    "informal": "O08-I02",
    "inundacao": "O13-I04",
    "violencia_mulher": "O05-I02",
    "desemprego_jovem": "O08-I04",
    "rua_dois_anos": "O10-I04",
    "agua_perdida": "O12-I01",
    "reciclagem": "O12-I02",
}
# Uma parte só do indicador: código, tipo de recorte e categoria.
_CRIME, _EQUIPAMENTO = "NATUREZA DO CRIME", "TIPO DE EQUIPAMENTO"
PARTES = {
    # O total do arquivo soma mortes e tentativas.
    "feminicidio": ("O05-I02b", _CRIME, "Homicídio Consumado"),
    "feminicidio_tentado": ("O05-I02b", _CRIME, "Homicídio Tentado"),
    "a_pe_saude": ("O11-I19", _EQUIPAMENTO, "Saúde - Centro de Saúde"),
    "a_pe_infantil": ("O11-I19", _EQUIPAMENTO, "Educação - Ensino Infantil"),
    "a_pe_fundamental": ("O11-I19", _EQUIPAMENTO, "Educação - Ensino Fundamental"),
    "a_pe_esporte": ("O11-I19", _EQUIPAMENTO, "Esporte e Lazer"),
}
# Os indicadores que também saem por regional, só no último ano.
POR_REGIONAL = {"cultura_a_pe": "O11-I21"}
_CIDADE, _REGIONAL = "MUNICÍPIO", "TERRITORIAL - REGIONAL"
_REGIONAIS = {
    "BARREIRO": "Barreiro", "CENTRO SUL": "Centro-Sul", "HIPERCENTRO": "Hipercentro",
    "LESTE": "Leste", "NORDESTE": "Nordeste", "NOROESTE": "Noroeste", "NORTE": "Norte",
    "OESTE": "Oeste", "PAMPULHA": "Pampulha", "VENDA NOVA": "Venda Nova",
}  # fmt: skip


class PortalMudou(Exception):
    """O portal respondeu, mas sem o arquivo ou o indicador de sempre."""


class PortalBH:
    """A busca simples do portal de dados abertos da Prefeitura."""

    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def _pedir(self, acao: str, **campos: Any) -> dict[str, Any]:
        resposta = json.loads(self._cliente.obter(f"{API}/{acao}?{urlencode(campos)}"))
        if not resposta.get("success"):
            raise PortalMudou(f"{acao} recusou {campos}")
        return resposta["result"]

    def _arquivos(self, conjunto: str, nome: str) -> dict[tuple[int, ...], str]:
        """A data no nome do arquivo → o id. Os marcados como DESATIVADO ficam de fora."""
        achados = {}
        for r in self._pedir("package_show", id=conjunto)["resources"]:
            data = re.match(nome, r["name"])
            if data and r["datastore_active"] and "DESATIVADO" not in r["name"].upper():
                achados[tuple(int(p) for p in data.groups())] = r["id"]
        if not achados:
            raise PortalMudou(f"Nenhum arquivo em {conjunto}")
        return achados


class ConectorIndicadoresBH(PortalBH):
    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: a Prefeitura revisa os anos anteriores.
        arquivos = self._arquivos(ODS, r"(\d{4}) - Indicadores")
        lido = self._pedir(
            "datastore_search",
            resource_id=arquivos[max(arquivos)],
            filters=json.dumps(
                {
                    "CODIND": sorted({*SERIES.values(), *(p[0] for p in PARTES.values())}),
                    "TIPO_DESAGREGA": [_CIDADE, _REGIONAL, _CRIME, _EQUIPAMENTO],
                },
                ensure_ascii=False,
            ),
            fields="CODIND,TIPO_DESAGREGA,CATEGORIA,ANO,VALOR,OBSERVACOES_COMPLEMENTARES,DATA_ATUALIZACAO",
            limit=POR_PAGINA,
        )
        if len(lido["records"]) != lido["total"]:
            raise PortalMudou(f"Vieram {len(lido['records'])} linhas de {lido['total']}")
        payload = {
            "indicador": "cidade",
            "series": series(lido["records"]),
            "regionais": regionais(lido["records"]),
        }
        return [RawItem(source_id=self.name, url=f"{PORTAL}/{ODS}", payload=payload)]

    def parse(self, raw: RawItem) -> list[Item]:
        return [
            Item(
                source_id=raw.source_id,
                tipo="indicador",
                titulo="Indicadores da Prefeitura para BH",
                url=raw.url,
            )
        ]


class ConectorRuaBH(PortalBH):
    def fetch(self, since: datetime) -> list[RawItem]:
        arquivos = self._arquivos(RUA, r"(\d\d)/(\d{4}) - POPULA")
        por_mes = {(ano, mes): id_ for (mes, ano), id_ in arquivos.items()}
        ano, mes = max(por_mes)
        # O mesmo mês de cada ano, para comparar igual com igual.
        totais = {
            f"{a}-{m:02}": self._pedir("datastore_search", resource_id=id_, limit=0)["total"]
            for (a, m), id_ in sorted(por_mes.items())
            if m == mes
        }
        lido = self._pedir(
            "datastore_search", resource_id=por_mes[ano, mes], fields="REGIONAL", limit=POR_PAGINA
        )
        if len(lido["records"]) != lido["total"] or not all(totais.values()):
            raise PortalMudou(f"Vieram {len(lido['records'])} linhas de {lido['total']}")
        contagem = Counter(_REGIONAIS.get(linha["REGIONAL"]) for linha in lido["records"])
        sem_regional = contagem.pop(None, 0)
        if sem_regional > lido["total"] / 5:
            raise PortalMudou("Os nomes das regionais mudaram")
        payload = {
            "indicador": "rua",
            "totais": totais,
            "regionais": dict(contagem.most_common()),
            "sem_regional": sem_regional,
        }
        return [RawItem(source_id=self.name, url=f"{PORTAL}/{RUA}", payload=payload)]

    def parse(self, raw: RawItem) -> list[Item]:
        return [
            Item(
                source_id=raw.source_id,
                tipo="indicador",
                titulo="Pessoas em situação de rua no Cadastro Único de BH",
                url=raw.url,
            )
        ]


def series(linhas: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Cada indicador com os anos em ordem, e se o último ano ainda é preliminar."""
    saida = {}
    escolhidas = {nome: (codigo, _CIDADE, None) for nome, codigo in SERIES.items()} | PARTES
    for nome, (codigo, recorte, categoria) in escolhidas.items():
        dele = [
            x
            for x in linhas
            if (x["CODIND"], x["TIPO_DESAGREGA"]) == (codigo, recorte)
            and categoria in (None, x["CATEGORIA"])
            and _numero(x["VALOR"]) is not None
        ]
        if not dele:
            raise PortalMudou(f"O indicador {codigo} ({categoria or 'cidade'}) sumiu")
        dele.sort(key=lambda x: int(x["ANO"]))
        saida[nome] = {
            "codigo": codigo,
            "anos": {str(x["ANO"]): _numero(x["VALOR"]) for x in dele},
            # Só vale para o último ano: a nota da inundação fala de um ano que já passou.
            "preliminar": "último ano são preliminares"
            in (dele[-1]["OBSERVACOES_COMPLEMENTARES"] or ""),
            "atualizado": dele[-1]["DATA_ATUALIZACAO"],
        }
    return saida


def regionais(linhas: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """O valor de cada regional no último ano publicado."""
    saida = {}
    for nome, codigo in POR_REGIONAL.items():
        dele = [x for x in linhas if (x["CODIND"], x["TIPO_DESAGREGA"]) == (codigo, _REGIONAL)]
        if not dele:
            raise PortalMudou(f"O indicador {codigo} não sai mais por regional")
        ano = max(int(x["ANO"]) for x in dele)
        valores = {x["CATEGORIA"]: _numero(x["VALOR"]) for x in dele if int(x["ANO"]) == ano}
        saida[nome] = {"ano": ano, "valores": {r: v for r, v in valores.items() if v is not None}}
    return saida


def _numero(texto: Any) -> float | None:
    """ "1,38" → 1.38; vazio, "-" e "ND" não são zero."""
    try:
        return round(float(str(texto).strip().replace(",", ".")), 2)
    except ValueError:
        return None
