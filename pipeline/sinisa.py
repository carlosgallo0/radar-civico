"""BH e as outras capitais no Sinisa, o sistema nacional de saneamento, para o quadro do painel.

Lê as planilhas municipais de água e de esgoto que o Ministério das Cidades publica uma vez por
ano e grava `site/src/lib/sinisa.json`. Não é recorrente: roda à mão quando sair o ano novo,
depois de acrescentar os endereços em `PLANILHAS`.

Por domicílio, e não pela água consumida: é assim que a ANA mede as metas de 2033 (Norma de
Referência 8/2024). O Sinisa deixa em branco o que passa de 100% (mais ligações que domicílios
estimados); aqui isso vira "acima", para não se confundir com o campo que ninguém preencheu.

Uso: uv run python -m pipeline.sinisa
"""

import io
import json
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import openpyxl

from connectors.http import ClienteEducado

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "site/src/lib/sinisa.json"
PAGINA = (
    "https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/saneamento/sinisa/"
    "resultados-sinisa"
)
# Ano de referência → (água, esgoto). O último é o que o quadro mostra.
PLANILHAS = {
    2024: ("SINISA_Resultados_Ref2024.zip", "SINISA_ESGOTO_Planilhas_2024.zip"),
    2025: ("2026/SINISA_Planilhas_Agua_2025.zip", "2026/SINISA_Planilhas_Esgoto_20252.zip"),
}
PUBLICADO = "2026-12-18"  # data escrita nas planilhas de 2025
TAMANHO_MAXIMO = 60 * 1024 * 1024
BH = 3106200

# Indicador → (código, campos sem os quais o Sinisa não calcula).
INDICADORES = {
    "agua": ("IAG0004", ("GTA0009", "GTA0016")),
    "esgoto": ("IES0007", ("GTE0009", "GTE0019")),
    "perdas": ("IAG2013", ()),
}
VOLUMES = ("GTA1001", "GTA1009", "GTA1203", "GTA1207", "GTA1211")
LITROS_POR_SEGUNDO = 1e6 / (365 * 24 * 3600)  # as planilhas vêm em mil m³ por ano
Tabela = dict[int, dict[str, Any]]


class PlanilhaMudou(Exception):
    """A planilha chegou, mas sem as colunas ou as capitais de sempre."""


def capitais(conteudo: bytes, arquivo: str) -> Tabela:
    """As 27 capitais de uma planilha da base municipal: código do IBGE → {coluna: valor}.

    Os códigos (IAG0004, GTE0009…) ficam numa linha do cabeçalho, que muda de lugar conforme o
    ano; as colunas do município têm o nome numa linha qualquer acima.
    """
    with zipfile.ZipFile(io.BytesIO(conteudo)) as pacote:
        nomes = [
            n
            for n in pacote.namelist()
            if "Base Municipal/" in n and arquivo in n and n.endswith(".xlsx")
        ]
        if len(nomes) != 1:
            raise PlanilhaMudou(f"{arquivo}: esperava uma planilha, achei {nomes}")
        livro = openpyxl.load_workbook(io.BytesIO(pacote.read(nomes[0])), read_only=True)
    colunas: dict[str, int] = {}
    achadas: Tabela = {}
    for linha in livro.worksheets[0].iter_rows(values_only=True):
        for j, celula in enumerate(linha):
            nome = str(celula or "").strip()
            if nome in ("Município", "UF", "Capital") or (len(nome) == 7 and nome[3:].isdigit()):
                colunas.setdefault(nome, j)
        if not isinstance(linha[0], int | float) or "Capital" not in colunas:
            continue
        if str(linha[colunas["Capital"]] or "").strip().lower() == "sim":
            achadas[int(linha[0])] = {nome: linha[j] for nome, j in colunas.items()}
    if len(achadas) != 27:
        raise PlanilhaMudou(f"{arquivo}: {len(achadas)} capitais em vez de 27")
    return achadas


def valor(linha: dict[str, Any], indicador: str) -> float | str | None:
    """O número, "acima" (passou de 100% e o Sinisa não publica) ou None (não informado)."""
    codigo, obrigatorios = INDICADORES[indicador]
    if codigo not in linha:
        raise PlanilhaMudou(f"sem a coluna {codigo}")
    lido = linha[codigo]
    if isinstance(lido, int | float):
        return round(float(lido), 2)
    preenchidos = all(isinstance(linha.get(c), int | float) for c in obrigatorios)
    return "acima" if obrigatorios and preenchidos else None


def perda_sem_importada(linha: dict[str, Any]) -> float:
    """A conta oficial das perdas (IAG2013), sem a "água importada".

    A Copasa diz ter preenchido errado esse campo em BH. Sem ele, dá os 38% que ela defende.
    """
    produzida, _, exportada, autorizada, consumida = (float(linha[c]) for c in VOLUMES)
    return round(100 * (produzida - exportada - autorizada - consumida) / produzida, 2)


def caminho(linha: dict[str, Any]) -> dict[str, int]:
    """A água de BH em litros por segundo, da saída da estação até o esgoto tratado.

    `entra` = `perdida` + `outros` + `usada`. Sem a "água importada" (ver `perda_sem_importada`).
    `outros` soma o que vai para cidades vizinhas e o uso operacional, de emergência e social.
    """
    produzida, _, exportada, autorizada, consumida = (float(linha[c]) for c in VOLUMES)
    volumes = {
        "entra": produzida,
        "perdida": produzida - exportada - autorizada - consumida,
        "outros": exportada + autorizada,
        "usada": consumida,
        "coletado": float(linha["GTE1002"]),
        "tratado": float(linha["GTE1014"]),
    }
    return {nome: round(v * LITROS_POR_SEGUNDO) for nome, v in volumes.items()}


def juntar(agua: bytes, esgoto: bytes) -> Tabela:
    """As quatro planilhas de um ano, numa tabela só."""
    partes = [
        capitais(agua, "AGUA_Indicadores"),
        capitais(agua, "Gestão Técnica"),
        capitais(esgoto, "ESGOTO_Indicadores"),
        capitais(esgoto, "Gestão Técnica"),
    ]
    return {ibge: {k: v for p in partes for k, v in p[ibge].items()} for ibge in partes[0]}


def montar(anos: dict[int, Tabela], quando: str) -> dict[str, Any]:
    ultimo = max(anos)
    return {
        "url": f"{PAGINA}/{int(PUBLICADO[:4])}",
        "ano": ultimo,
        "publicado": PUBLICADO,
        "extraido_em": quando,
        "capitais": [
            {
                "nome": linha["Município"],
                "uf": linha["UF"],
                **{i: valor(linha, i) for i in INDICADORES},
            }
            for _, linha in sorted(anos[ultimo].items(), key=lambda par: par[1]["Município"])
        ],
        "bh": [
            {
                "ano": ano,
                **{i: valor(tabela[BH], i) for i in INDICADORES},
                "perdas_sem_importada": perda_sem_importada(tabela[BH]),
                # Produzida e importada, em litros por segundo.
                "agua_ls": round(
                    (float(tabela[BH]["GTA1001"]) + float(tabela[BH]["GTA1009"]))
                    * LITROS_POR_SEGUNDO
                ),
            }
            for ano, tabela in sorted(anos.items())
        ],
        "caminho": caminho(anos[ultimo][BH]),
    }


def main() -> None:
    cliente = ClienteEducado()
    anos = {
        ano: juntar(*(cliente.obter(f"{PAGINA}/{a}", maximo=TAMANHO_MAXIMO) for a in arquivos))
        for ano, arquivos in PLANILHAS.items()
    }
    dados = montar(anos, datetime.now(UTC).date().isoformat())
    SAIDA.write_text(
        json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    for linha in dados["bh"]:
        print(linha)


if __name__ == "__main__":
    main()
