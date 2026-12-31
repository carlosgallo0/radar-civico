"""O esgoto nos rios de BH: as coletas do Igam na foz do Arrudas e do Onça, desde 1997.

Lê as planilhas do Projeto Águas de Minas no repositório do Igam e grava
`site/src/lib/qualidade_agua.json`. Não é recorrente: roda à mão quando sair o ano novo, depois
de acrescentar o item em `ITENS`.

A medida é a DBO, o oxigênio que a matéria orgânica da água consome: quanto mais esgoto, maior.
O limite depende da classe do rio (Deliberação Normativa Copam/CERH-MG 8/2022): até 10 mg/L na
classe 3, a do Arrudas e do Onça, e até 5 na classe 2. As planilhas não trazem o IQA pronto.

O repositório é lento e às vezes não responde. Com uma pasta, as planilhas baixadas ficam nela, e
rodar de novo continua de onde parou.

Uso: uv run python -m pipeline.qualidade_agua [pasta]
"""

import io
import json
import re
import sys
from collections.abc import Iterable, Iterator
from datetime import UTC, date, datetime, timedelta
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import openpyxl
import xlrd

from connectors.http import ClienteEducado

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "site/src/lib/qualidade_agua.json"
REPOSITORIO = "http://www.repositorioigam.meioambiente.mg.gov.br/handle/123456789/"
COLECAO = REPOSITORIO + "405"
TAMANHO_MAXIMO = 40 * 1024 * 1024
# Os itens da coleção que têm todo o estado, do mais velho ao mais novo.
ITENS = (
    411, 412, 413, 414,  # 1997 a 2016, de cinco em cinco anos
    3077,  # 2017
    2386, 2387, 3049, 3050,  # 2018, por trimestre
    3165, 3185, 3216, 3234,  # 2019
    3496, 3497, 3512,  # 2020
    3832, 3977,  # 2021
    4132, 4302,  # 2022
    4322, 4673, 4734,  # 2023
    4735, 4822, 5223,  # 2024
    5275,  # 2025
)  # fmt: skip
# Ponto → (código no Igam, onde fica, limite da DBO em mg/L pela classe do trecho).
PONTOS = {
    "arrudas": ("BV155", "Ribeirão Arrudas, perto da foz no Rio das Velhas", 10),
    "onca": ("BV154", "Ribeirão do Onça, perto da foz no Rio das Velhas", 10),
    "velhas_antes": ("BV067", "Rio das Velhas, antes de receber os ribeirões de BH", 5),
}
_PLANILHA = re.compile(r'href="([^"]*/bitstream/[^"]+\.xlsx?)"', flags=re.I)


class PlanilhaMudou(Exception):
    """A planilha chegou, mas sem as colunas ou as coletas de sempre."""


def folhas(conteudo: bytes) -> Iterator[Iterable[tuple[Any, ...]]]:
    """As linhas de cada folha, em .xls ou .xlsx: o repositório tem os dois."""
    if conteudo.startswith(b"PK"):
        livro = openpyxl.load_workbook(io.BytesIO(conteudo), read_only=True, data_only=True)
        yield from (aba.iter_rows(values_only=True) for aba in livro.worksheets)
    else:
        antigo = xlrd.open_workbook(file_contents=conteudo)
        yield from ((tuple(aba.row_values(n)) for n in range(aba.nrows)) for aba in antigo.sheets())


def dia(valor: Any) -> str:
    """A data da coleta; no .xls, ela vem como o número de dias desde 30/12/1899."""
    if isinstance(valor, datetime):
        return valor.date().isoformat()
    if isinstance(valor, int | float):
        return (date(1899, 12, 30) + timedelta(days=int(valor))).isoformat()
    raise PlanilhaMudou(f"Data ilegível: {valor!r}")


def numero(valor: Any) -> float | None:
    if isinstance(valor, str):
        valor = valor.strip().replace(",", ".")
    try:
        return round(float(valor), 1)
    except (TypeError, ValueError):
        return None


def coletas(linhas: Iterable[tuple[Any, ...]]) -> dict[str, dict[str, float]]:
    """A DBO de cada coleta dos nossos pontos: código → {dia: mg/L}.

    O cabeçalho muda de lugar e de colunas conforme o ano. "Menor que 2" (o mínimo que o
    laboratório mede) entra como 2, que não muda a conta de quem passou do limite.
    """
    codigos = {codigo for codigo, _, _ in PONTOS.values()}
    colunas: tuple[int, int, int] | None = None
    achadas: dict[str, dict[str, float]] = {}
    for linha in linhas:
        if colunas is None:
            nomes = [str(c or "").strip().lower() for c in linha]
            if "data de amostragem" in nomes:
                try:
                    dbo = next(i for i, n in enumerate(nomes) if n.startswith("demanda bioq"))
                    colunas = nomes.index("estação"), nomes.index("data de amostragem"), dbo
                except (ValueError, StopIteration) as erro:
                    raise PlanilhaMudou("Cabeçalho sem a estação ou a DBO") from erro
            continue
        estacao, quando, dbo = (linha[c] for c in colunas)
        codigo = str(estacao or "").strip()
        if codigo in codigos and (valor := numero(dbo)) is not None:
            achadas.setdefault(codigo, {})[dia(quando)] = valor
    return achadas


def endereco(pagina: str, item: int) -> str:
    links = {unescape(link) for link in _PLANILHA.findall(pagina)}
    if len(links) != 1:
        raise PlanilhaMudou(f"Item {item}: esperava uma planilha, achei {len(links)}")
    return urljoin(REPOSITORIO, links.pop())


def montar(lidas: Iterable[dict[str, dict[str, float]]], quando: str) -> dict[str, Any]:
    juntas: dict[str, dict[str, float]] = {}
    for planilha in lidas:
        for codigo, dias in planilha.items():
            juntas.setdefault(codigo, {}).update(dias)
    if faltam := [c for c, _, _ in PONTOS.values() if c not in juntas]:
        raise PlanilhaMudou(f"Nenhuma coleta em {', '.join(faltam)}")
    return {
        "url": COLECAO,
        "extraido_em": quando,
        "pontos": {
            nome: {
                "codigo": codigo,
                "onde": onde,
                "limite": limite,
                "coletas": [list(par) for par in sorted(juntas[codigo].items())],
            }
            for nome, (codigo, onde, limite) in PONTOS.items()
        },
    }


def baixar(cliente: ClienteEducado, item: int, pasta: Path | None = None) -> bytes:
    guardada = pasta / f"{item}.planilha" if pasta else None
    if guardada and guardada.exists():
        return guardada.read_bytes()
    pagina = cliente.obter(f"{REPOSITORIO}{item}").decode("utf-8", "replace")
    planilha = cliente.obter(endereco(pagina, item), maximo=TAMANHO_MAXIMO)
    if guardada:
        guardada.parent.mkdir(parents=True, exist_ok=True)
        guardada.write_bytes(planilha)
    return planilha


def main() -> None:
    cliente = ClienteEducado()
    pasta = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    lidas = []
    for item in ITENS:
        planilha = baixar(cliente, item, pasta)
        doitem = [c for linhas in folhas(planilha) if (c := coletas(linhas))]
        if not doitem:
            raise PlanilhaMudou(f"Item {item}: nenhuma coleta dos nossos pontos")
        lidas += doitem
        print(item, sum(len(d) for c in doitem for d in c.values()), "coletas", flush=True)
    dados = montar(lidas, datetime.now(UTC).date().isoformat())
    SAIDA.write_text(
        json.dumps(dados, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    main()
