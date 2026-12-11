"""Pagamentos da Prefeitura de BH, dia a dia (Portal de Dados Abertos, dados.pbh.gov.br).

O arquivo do ano tem mais de 200 MB. Pela API dá para pedir só as colunas que interessam.
Há nele nomes de cidadãos (aluguel social, restituição de imposto): são descartados na
leitura, e só o total deles é somado. Guardam-se apenas empresas e entidades, por CNPJ.
"""

import csv
import io
import json
import re
from collections import defaultdict
from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlencode

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado

API = "https://ckan.pbh.gov.br/api/3/action"
CONJUNTO = "8617b167-e051-4ea9-a10b-39a5f1bc97ac"
PAGINA = "https://dados.pbh.gov.br/dataset/despesas-orcamentarias"
COLUNAS = (
    "DT_MOVIMENTO", "NOME_CREDOR", "NUM_DOCUMENTO_CREDOR", "ELEMENTO_DESPESA", "FUNCAO",
    "VL_PAGO", "VL_PAGO_RESTO_PAGAR",
)  # fmt: skip
POR_PAGINA = 32000  # o máximo que a API entrega
MAXIMO_DE_PAGINAS = 30

DIAS = 20
POR_DIA = 5
EMPRESAS = 40

# O que não é compra nem serviço: salário, encargo, aposentadoria, dívida, sentença, restituição.
_FORA = {
    "01", "03", "04", "05", "11", "13", "16", "21", "22", "34", "47", "48", "71", "91", "93",
}  # fmt: skip
# Órgãos da própria Prefeitura, pelo começo do CNPJ.
_DA_CASA = {
    "18.715.383",  # Prefeitura
    "16.692.121",  # Hospital Odilon Behrens
    "14.885.342",  # fundo de previdência
    "41.657.081",  # BHTrans
    "16.673.998",  # SLU
    "18.239.038",  # Prodabel
    "17.444.886",  # Sudecap
    "17.201.336",  # Urbel
}
_CNPJ = re.compile(r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}")

Linha = dict[str, str]


class GastoMudou(Exception):
    """A Prefeitura mudou o arquivo, ou ele mudou no meio da leitura."""


class ConectorGastoBH:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: o total do ano pede o ano inteiro.
        ano, recurso = self._recurso()
        payload = {"ano": ano, "lido_em": datetime.now(UTC).date().isoformat()}
        payload |= resumir(self._linhas(recurso))
        return [RawItem(source_id=self.name, url=f"{PAGINA}?ano={ano}", payload=payload)]

    def parse(self, raw: RawItem) -> list[Item]:
        return [
            Item(
                source_id=raw.source_id,
                tipo="indicador",
                titulo=f"Pagamentos da Prefeitura em {raw.payload['ano']}",
                url=raw.url,
            )
        ]

    def _pedir(self, acao: str, **campos: Any) -> dict[str, Any]:
        return json.loads(self._cliente.obter(f"{API}/{acao}?{urlencode(campos)}"))["result"]

    def _recurso(self) -> tuple[int, str]:
        """O arquivo do ano mais recente."""
        anos = {
            int(r["name"][:4]): r["id"]
            for r in self._pedir("package_show", id=CONJUNTO)["resources"]
            if re.match(r"\d{4} Despesas", r["name"]) and r["datastore_active"]
        }
        if not anos:
            raise GastoMudou("Nenhum arquivo de despesas")
        return max(anos), anos[max(anos)]

    def _linhas(self, recurso: str) -> list[Linha]:
        linhas: list[Linha] = []
        for pagina in range(MAXIMO_DE_PAGINAS):
            lido = self._pedir(
                "datastore_search",
                resource_id=recurso,
                fields=",".join(COLUNAS),
                records_format="csv",
                sort="_id",
                limit=POR_PAGINA,
                offset=pagina * POR_PAGINA,
            )
            novas = list(csv.DictReader(io.StringIO(lido["records"]), fieldnames=COLUNAS))
            linhas += novas
            if len(novas) < POR_PAGINA:
                if len(linhas) != lido["total"]:
                    raise GastoMudou(f"Vieram {len(linhas)} linhas de {lido['total']}")
                return linhas
        raise GastoMudou("Mais páginas que o normal")


def resumir(linhas: Iterable[Linha]) -> dict[str, Any]:
    """O total de cada dia e o que cada empresa recebeu, por área."""
    por_dia: dict[str, float] = defaultdict(float)
    empresas: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    do_dia: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    nomes: dict[str, str] = {}
    for linha in linhas:
        valor = float(linha["VL_PAGO"] or 0) + float(linha["VL_PAGO_RESTO_PAGAR"] or 0)
        if not valor:
            continue
        dia = linha["DT_MOVIMENTO"][:10]
        por_dia[dia] += valor
        raiz = fornecedor(linha)
        if not raiz:
            continue
        nomes[raiz] = linha["NOME_CREDOR"].strip()
        empresas[raiz][linha["FUNCAO"].split(" - ", 1)[-1].strip().upper()] += valor
        do_dia[dia][raiz] += valor
    if not por_dia:
        raise GastoMudou("Nenhum pagamento no arquivo")
    # Fim de semana às vezes tem estorno, sem pagamento.
    dias = sorted((d for d, v in por_dia.items() if v > 100_000), reverse=True)
    return {
        "total": sum(por_dia.values()),
        "dias": [
            {
                "dia": dia,
                "valor": por_dia[dia],
                "empresas": [
                    {"cnpj": c, "nome": nomes[c], "valor": v}
                    for c, v in _maiores(do_dia[dia], POR_DIA)
                ],
            }
            for dia in dias[:DIAS]
        ],
        "empresas": [
            {"cnpj": c, "nome": nomes[c], "valor": v, "areas": dict(empresas[c])}
            for c, v in _maiores({c: sum(a.values()) for c, a in empresas.items()}, EMPRESAS)
        ],
    }


def fornecedor(linha: Linha) -> str | None:
    """O começo do CNPJ, que é o mesmo na matriz e nas filiais. Vazio se não for fornecedor."""
    documento = linha["NUM_DOCUMENTO_CREDOR"].strip()
    raiz = documento[:10]
    if not _CNPJ.fullmatch(documento) or raiz in _DA_CASA:
        return None
    return None if linha["ELEMENTO_DESPESA"][:2] in _FORA else raiz


def _maiores(valores: dict[str, float], quantos: int) -> list[tuple[str, float]]:
    positivos = [(c, v) for c, v in valores.items() if v > 0]
    return sorted(positivos, key=lambda x: -x[1])[:quantos]
