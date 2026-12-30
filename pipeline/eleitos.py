"""Os eleitos e os primeiros suplentes de vereador em BH, em 2024, pelo TSE.

Lê dois arquivos do TSE, os candidatos (`consulta_cand`) e a votação por zona
(`votacao_candidato_munzona`), e grava `docs/eleitos_cmbh_2024.yaml`: quem se elegeu, por qual
partido, com quantos votos, e os primeiros suplentes de cada lista, que são quem assume quando
um titular sai. A composição da Câmara (`pipeline/composicao.py`) cruza esse arquivo com o que a
Câmara publica hoje.

Eleição é dado parado: roda à mão, uma vez por eleição. Os arquivos brutos (uns 125 MB) não
entram no repositório. Números de controle em docs/modulo_camara_votos.md, seção 5.3.

Uso: uv run python -m pipeline.eleitos [pasta com os .zip já baixados]
"""

import csv
import io
import sys
import zipfile
from collections import defaultdict
from collections.abc import Iterable, Iterator
from pathlib import Path

import yaml

from connectors.http import ClienteEducado
from pipeline.composicao import Partidos

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "docs" / "eleitos_cmbh_2024.yaml"
TSE = "https://cdn.tse.jus.br/estatistica/sead/odsele"
ARQUIVOS = {
    "candidatos": f"{TSE}/consulta_cand/consulta_cand_2024.zip",
    "votos": f"{TSE}/votacao_candidato_munzona/votacao_candidato_munzona_2024.zip",
}
BH = "41238"  # código do TSE; o do IBGE é 3106200
ELEICAO = "2024-10-06"
CADEIRAS = 41
# Quantos suplentes de cada lista guardar: quem assume quando um titular sai.
SUPLENTES_POR_LISTA = 5
SITUACOES = {"ELEITO POR QP": "eleito", "ELEITO POR MÉDIA": "eleito", "SUPLENTE": "suplente"}


def linhas_de_mg(arquivo: zipfile.ZipFile) -> Iterator[dict[str, str]]:
    nome = next(n for n in arquivo.namelist() if n.endswith("_MG.csv"))
    with arquivo.open(nome) as bruto:
        yield from csv.DictReader(io.TextIOWrapper(bruto, encoding="latin-1"), delimiter=";")


def de_vereador_em_bh(linhas: Iterable[dict[str, str]], campo: str) -> Iterator[dict[str, str]]:
    for linha in linhas:
        if linha[campo].lstrip("0") == BH and linha["DS_CARGO"].upper() == "VEREADOR":
            yield linha


def somar_votos(linhas: Iterable[dict[str, str]]) -> dict[str, int]:
    """Votos nominais válidos de cada candidatura, somadas as zonas."""
    votos: dict[str, int] = defaultdict(int)
    for linha in de_vereador_em_bh(linhas, "CD_MUNICIPIO"):
        if linha["NR_TURNO"] == "1":
            votos[linha["SQ_CANDIDATO"]] += int(linha["QT_VOTOS_NOMINAIS_VALIDOS"])
    return dict(votos)


def escolher(
    linhas: Iterable[dict[str, str]], votos: dict[str, int], partidos: Partidos
) -> list[dict]:
    """Os eleitos e, de cada lista (federação ou partido), os primeiros suplentes."""
    candidatos: dict[str, dict] = {}
    for linha in de_vereador_em_bh(linhas, "SG_UE"):
        situacao = SITUACOES.get(linha["DS_SIT_TOT_TURNO"])
        if not situacao or linha["SQ_CANDIDATO"] in candidatos:
            continue
        federacao = linha["SG_FEDERACAO"] if linha["NR_FEDERACAO"] not in ("", "-1") else None
        candidatos[linha["SQ_CANDIDATO"]] = {
            "sq": linha["SQ_CANDIDATO"],
            "nome_urna": linha["NM_URNA_CANDIDATO"],
            "numero": int(linha["NR_CANDIDATO"]),
            "partido": partidos.sigla(linha["SG_PARTIDO"]) or linha["SG_PARTIDO"],
            "lista": federacao or linha["SG_PARTIDO"],
            "situacao": situacao,
            "votos": votos.get(linha["SQ_CANDIDATO"], 0),
            "genero": linha["DS_GENERO"].lower(),
        }
    eleitos = [c for c in candidatos.values() if c["situacao"] == "eleito"]
    if len(eleitos) != CADEIRAS:
        raise ValueError(f"O TSE trouxe {len(eleitos)} eleitos, e não {CADEIRAS}")
    por_lista: dict[str, list[dict]] = defaultdict(list)
    for c in candidatos.values():
        if c["situacao"] == "suplente":
            por_lista[c["lista"]].append(c)
    suplentes = []
    for lista in por_lista.values():
        lista.sort(key=lambda c: (-c["votos"], c["nome_urna"]))
        for ordem, c in enumerate(lista[:SUPLENTES_POR_LISTA], start=1):
            suplentes.append({**c, "suplencia": ordem})
    # Só ficam os suplentes das listas que elegeram alguém: nas outras, ninguém assume.
    com_eleito = {c["lista"] for c in eleitos}
    suplentes = [c for c in suplentes if c["lista"] in com_eleito]
    ordem = lambda c: (c["situacao"] != "eleito", c["lista"], -c["votos"])  # noqa: E731
    return sorted(eleitos + suplentes, key=ordem)


def baixar(pasta: Path | None) -> dict[str, zipfile.ZipFile]:
    if pasta:
        return {k: zipfile.ZipFile(pasta / url.rsplit("/", 1)[-1]) for k, url in ARQUIVOS.items()}
    cliente = ClienteEducado()
    return {
        k: zipfile.ZipFile(io.BytesIO(cliente.obter(url, maximo=200_000_000)))
        for k, url in ARQUIVOS.items()
    }


def main(argv: list[str]) -> None:
    arquivos = baixar(Path(argv[0]) if argv else None)
    partidos = Partidos.carregar()
    votos = somar_votos(linhas_de_mg(arquivos["votos"]))
    lista = escolher(linhas_de_mg(arquivos["candidatos"]), votos, partidos)
    cabecalho = (
        "# Gerado por `uv run python -m pipeline.eleitos`: não editar à mão.\n"
        "# Vereador em BH, 1º turno de 2024 (TSE). Eleitos e os primeiros suplentes de cada\n"
        "# lista; `lista` é a federação ou o partido, e `suplencia`, a ordem de quem assume.\n"
    )
    corpo = yaml.safe_dump(
        {"eleicao": ELEICAO, "fonte": ARQUIVOS, "candidatos": lista},
        allow_unicode=True,
        sort_keys=False,
        width=100,
    )
    SAIDA.write_text(cabecalho + corpo, encoding="utf-8", newline="\n")
    eleitos = [c for c in lista if c["situacao"] == "eleito"]
    print(f"{len(eleitos)} eleitos e {len(lista) - len(eleitos)} suplentes em {SAIDA}")


if __name__ == "__main__":
    main(sys.argv[1:])
