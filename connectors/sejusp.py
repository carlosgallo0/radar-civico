"""Assassinatos e roubos em BH, mês a mês (Sejusp, pelo portal de dados abertos de Minas).

O site da Sejusp não atende fora do Brasil (a conexão não sai do GitHub), e o portal
`dados.mg.gov.br` publica os mesmos arquivos pela API CKAN. São agregados por município, mês
e natureza do crime, sem dado de pessoa: do estado inteiro, só BH fica.
- Assassinatos: vítimas de homicídio consumado, desde 2012, num arquivo só. O portal
  atualiza esse arquivo com alguns meses de atraso.
- Roubos: roubo consumado, num arquivo de crimes violentos por ano, desde 2019.
O formato muda de um ano para outro (código de 6 ou 7 dígitos, natureza em caixa alta ou
não), e o conector acerta os dois. São uns 100 MB ao todo: uma vez por semana. O robots.txt
pede 10 s entre acessos; o portal é de órgão público e vale a LAI (ver a ADR 0015).
"""

import csv
import io
import json
import re
from datetime import datetime
from typing import Any

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado

PORTAL = "https://dados.mg.gov.br"
BELO_HORIZONTE = "310620"  # o código do IBGE sem o dígito verificador, que nem todo ano traz
TAMANHO_MAXIMO = 120 * 1024 * 1024
# Os roubos começam em 2019: o pior ano da série nova, e base de comparação desde então.
ROUBOS_DESDE = 2019

# indicador → (título, conjunto no portal, a natureza que vale, ou None para todas)
SERIES = {
    "assassinatos": ("Assassinatos em BH", "sejusp_homicidio_consumado", None),
    "roubos": ("Roubos em BH", "crimes-violentos", "ROUBO CONSUMADO"),
}
_POR_ANO = re.compile(r"Crimes Violentos (\d{4})$")


class PortalMudou(Exception):
    """O portal ou os arquivos não têm mais o que sempre tiveram."""


class ConectorSejusp:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: os arquivos vêm inteiros, e meses antigos são corrigidos depois.
        itens = []
        for indicador, (_, conjunto, natureza) in SERIES.items():
            pacote = json.loads(
                self._cliente.obter(f"{PORTAL}/api/3/action/package_show?id={conjunto}")
            )
            if not pacote.get("success"):
                raise PortalMudou(f"O portal não achou o conjunto {conjunto}")
            urls = escolher(pacote["result"]["resources"], indicador)
            lidos = [ler_csv(self._cliente.obter(url, maximo=TAMANHO_MAXIMO)) for url in urls]
            payload = {
                "indicador": indicador,
                "atualizado": pacote["result"].get("metadata_modified", "")[:10] or None,
                **contar(
                    [linha for de_bh, _ in lidos for linha in de_bh],
                    max(ate for _, ate in lidos),
                    natureza,
                ),
            }
            url = f"{PORTAL}/dataset/{conjunto}"
            itens.append(RawItem(source_id=self.name, url=url, payload=payload))
        return itens

    def parse(self, raw: RawItem) -> list[Item]:
        titulo = SERIES[raw.payload["indicador"]][0]
        return [Item(source_id=raw.source_id, tipo="indicador", titulo=titulo, url=raw.url)]


def escolher(recursos: list[dict[str, Any]], indicador: str) -> list[str]:
    """Os CSVs da série. Dos crimes violentos, um por ano: só os desde 2019."""
    csvs = [r for r in recursos if str(r.get("format", "")).upper() == "CSV"]
    if indicador == "roubos":
        csvs = [
            r
            for r in csvs
            if (m := _POR_ANO.match(r.get("name", "").strip())) and int(m[1]) >= ROUBOS_DESDE
        ]
    if not csvs:
        raise PortalMudou(f"Nenhum arquivo de {indicador} no conjunto")
    return [r["url"] for r in sorted(csvs, key=lambda r: r.get("name", ""))]


def _coluna(campos: list[str], *comecos: str) -> str:
    achada = next((c for c in campos if c.lower().startswith(comecos)), None)
    if achada is None:
        raise PortalMudou(f"Falta a coluna {comecos[0]!r} no arquivo")
    return achada


def ler_csv(conteudo: bytes) -> tuple[list[dict[str, Any]], str]:
    """As linhas de BH, já com nomes de sempre, e o último mês do arquivo ("2026-11").

    O último mês vem do estado inteiro: um mês sem crime em BH ainda é um mês contado.
    """
    leitor = csv.DictReader(io.StringIO(conteudo.decode("utf-8-sig", "replace")), delimiter=";")
    campos = leitor.fieldnames or []
    colunas = {
        "registros": _coluna(campos, "registros", "vítimas", "vitimas"),
        "natureza": _coluna(campos, "natureza"),
        "codigo": _coluna(campos, "cod"),
        "mes": _coluna(campos, "mes", "mês"),
        "ano": _coluna(campos, "ano"),
    }
    ultimo = (0, 0)
    de_bh = []
    try:
        for linha in leitor:
            ano, mes = int(linha[colunas["ano"]]), int(linha[colunas["mes"]])
            ultimo = max(ultimo, (ano, mes))
            if linha[colunas["codigo"]].strip().startswith(BELO_HORIZONTE):
                de_bh.append(
                    {
                        "ano": ano,
                        "mes": mes,
                        "natureza": linha[colunas["natureza"]].strip().upper(),
                        "registros": int(linha[colunas["registros"]]),
                    }
                )
    except (TypeError, ValueError) as erro:
        raise PortalMudou("Arquivo ilegível") from erro
    return de_bh, f"{ultimo[0]}-{ultimo[1]:02d}"


def contar(linhas: list[dict[str, Any]], ate: str, natureza: str | None) -> dict[str, Any]:
    """Total de cada mês de cada ano, até o último mês publicado."""
    ate_ano, ate_mes = (int(p) for p in ate.split("-"))
    anos: dict[str, list[int]] = {}
    try:
        for linha in linhas:
            if natureza and linha["natureza"] != natureza:
                continue
            ano = linha["ano"]
            meses = anos.setdefault(str(ano), [0] * (ate_mes if ano == ate_ano else 12))
            meses[linha["mes"] - 1] += linha["registros"]
    except IndexError as erro:
        raise PortalMudou("Mês fora do lugar") from erro
    if sum(anos.get(str(ate_ano - 1), [])) == 0:
        raise PortalMudou(f"Nenhum registro de BH em {ate_ano - 1}")
    return {"ate": ate, "meses": dict(sorted(anos.items()))}
