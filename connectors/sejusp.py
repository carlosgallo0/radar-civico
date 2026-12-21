"""Assassinatos e roubos em BH, mês a mês (Sejusp, dados abertos da segurança pública de Minas).

A página de dados abertos lista arquivos CSV que trocam de nome todo mês ("Atualizado Novembro
2026"); o conector acha os que interessam pelo começo do nome. Os arquivos são agregados por
município, mês e natureza do crime, sem dado de pessoa: do estado inteiro, só BH fica.
São grandes (de 13 a 55 MB), por isso a fonte roda uma vez por semana. Órgão público: vale a
LAI (ver a ADR 0015).
"""

import csv
import io
import re
from datetime import datetime
from html import unescape
from typing import Any
from urllib.parse import unquote, urljoin

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado

PAGINA = "https://www.seguranca.mg.gov.br/index.php/transparencia/dados-abertos"
BELO_HORIZONTE = "3106200"
TAMANHO_MAXIMO = 120 * 1024 * 1024
# Os roubos começam em 2019: o pior ano da série nova, e base de comparação desde então.
ROUBOS_DESDE = 2019

# indicador → (título, como o arquivo começa, a coluna que conta, a natureza que vale)
SERIES = {
    "assassinatos": (
        "Assassinatos em BH",
        "Banco Vitimas de Homicidio Consumado",
        "Vítimas",
        None,
    ),
    "roubos": ("Roubos em BH", "Banco Crimes Violentos", "Registros", "ROUBO CONSUMADO"),
}
_ARQUIVOS_DE_CRIMES = re.compile(r"Banco Crimes Violentos (\d{4}) a (\d{4})")
_ATUALIZADO = re.compile(r"Atualizado (\w+ \d{4})")


class PaginaMudou(Exception):
    """A página ou os arquivos não têm mais o que sempre tiveram."""


class ConectorSejusp:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: os arquivos vêm inteiros, e meses antigos são corrigidos depois.
        arquivos = links_dos_arquivos(self._cliente.obter(PAGINA).decode("utf-8", "replace"))
        itens = []
        for indicador, (_, comeco, coluna, natureza) in SERIES.items():
            escolhidos = escolher(arquivos, comeco)
            lidos = [ler_csv(self._cliente.obter(url, maximo=TAMANHO_MAXIMO)) for url in escolhidos]
            linhas = [linha for de_bh, _ in lidos for linha in de_bh]
            payload = {
                "indicador": indicador,
                "atualizado": atualizado(escolhidos),
                **contar(linhas, max(ate for _, ate in lidos), coluna, natureza),
            }
            itens.append(RawItem(source_id=self.name, url=f"{PAGINA}#{indicador}", payload=payload))
        return itens

    def parse(self, raw: RawItem) -> list[Item]:
        titulo = SERIES[raw.payload["indicador"]][0]
        return [Item(source_id=raw.source_id, tipo="indicador", titulo=titulo, url=raw.url)]


def links_dos_arquivos(html: str) -> dict[str, str]:
    """Nome do arquivo (sem a extensão) → endereço completo, para todo CSV da página."""
    arquivos = {}
    for href in re.findall(r'href="([^"]+\.csv)"', html, flags=re.I):
        url = urljoin(PAGINA, unescape(href))
        nome = unquote(url.rsplit("/", 1)[1])[: -len(".csv")]
        arquivos[nome] = url
    return arquivos


def escolher(arquivos: dict[str, str], comeco: str) -> list[str]:
    """Os arquivos da série. Os crimes violentos vêm em faixas de anos: só as desde 2019."""
    nomes = [n for n in arquivos if n.startswith(comeco)]
    if comeco == SERIES["roubos"][1]:
        nomes = [
            n for n in nomes if (m := _ARQUIVOS_DE_CRIMES.match(n)) and int(m[2]) >= ROUBOS_DESDE
        ]
    if not nomes:
        raise PaginaMudou(f"Nenhum arquivo que comece com {comeco!r} na página")
    return [arquivos[n] for n in sorted(nomes)]


def atualizado(urls: list[str]) -> str | None:
    """O mês da atualização, como o nome do arquivo diz: "Novembro 2026"."""
    datas = {m[1] for url in urls if (m := _ATUALIZADO.search(unquote(url)))}
    return datas.pop() if len(datas) == 1 else None


def ler_csv(conteudo: bytes) -> tuple[list[dict[str, str]], str]:
    """As linhas de BH e o último mês do arquivo ("2026-11"); o resto do estado não passa daqui.

    O último mês vem do estado inteiro: um mês sem crime em BH ainda é um mês contado.
    """
    leitor = csv.DictReader(io.StringIO(conteudo.decode("utf-8-sig")), delimiter=";")
    if faltam := {"Cod IBGE", "Mês", "Ano Fato", "Natureza"} - set(leitor.fieldnames or []):
        raise PaginaMudou(f"Faltam colunas no arquivo: {sorted(faltam)}")
    ultimo = (0, 0)
    de_bh = []
    try:
        for linha in leitor:
            ultimo = max(ultimo, (int(linha["Ano Fato"]), int(linha["Mês"])))
            if linha["Cod IBGE"] == BELO_HORIZONTE:
                de_bh.append(linha)
    except (TypeError, ValueError) as erro:
        raise PaginaMudou("Arquivo ilegível") from erro
    return de_bh, f"{ultimo[0]}-{ultimo[1]:02d}"


def contar(
    linhas: list[dict[str, str]], ate: str, coluna: str, natureza: str | None
) -> dict[str, Any]:
    """Total de cada mês de cada ano, até o último mês publicado."""
    ate_ano, ate_mes = (int(p) for p in ate.split("-"))
    anos: dict[str, list[int]] = {}
    try:
        for linha in linhas:
            if natureza and linha["Natureza"] != natureza:
                continue
            ano, mes = int(linha["Ano Fato"]), int(linha["Mês"])
            meses = anos.setdefault(str(ano), [0] * (ate_mes if ano == ate_ano else 12))
            meses[mes - 1] += int(linha[coluna])
    except (KeyError, TypeError, ValueError, IndexError) as erro:
        raise PaginaMudou("Arquivo ilegível") from erro
    if sum(anos.get(str(ate_ano - 1), [])) == 0:
        raise PaginaMudou(f"Nenhum registro de BH em {ate_ano - 1}")
    return {"ate": ate, "meses": dict(sorted(anos.items()))}
