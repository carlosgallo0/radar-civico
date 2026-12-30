"""Em que região de BH fica cada rolê: as 9 regionais da Prefeitura e o Hipercentro.

O contorno das regiões e a lista dos bairros vêm do WFS aberto da Prefeitura (BHMap, IDE-BHGEO) e
ficam em `pipeline/regioes.json`; as casas que não dizem o bairro, em `docs/casas_regiao.yaml`, à
mão. As duas mudam devagar: não é coleta recorrente (ADR 0021).

`territorios` diz onde um evento acontece; `sincronizar` grava isso em `civico.item_territorio`, e
o `exportar` põe no radar.json.

Uso: uv run python -m pipeline.regioes     # refaz o regioes.json
"""

import json
import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from functools import cache
from pathlib import Path
from typing import Any

import psycopg
import yaml

from connectors.http import ClienteEducado
from connectors.leis import BRASILIA
from pipeline.bacias import baixar, linhas, simplificar
from pipeline.epicos import normalizar

RAIZ = Path(__file__).resolve().parents[1]
BASE = Path(__file__).with_name("regioes.json")
CASAS = RAIZ / "docs/casas_regiao.yaml"
BH = "Belo Horizonte"
# Fora de BH: o site junta tudo num grupo só, e o município fica guardado.
ENTORNO = "entorno"
# O id de cada região, como vai para o site, e o nome que o leitor vê.
REGIOES = {
    "barreiro": "Barreiro",
    "centro-sul": "Centro-Sul",
    "hipercentro": "Hipercentro",
    "leste": "Leste",
    "nordeste": "Nordeste",
    "noroeste": "Noroeste",
    "norte": "Norte",
    "oeste": "Oeste",
    "pampulha": "Pampulha",
    "venda-nova": "Venda Nova",
}
# Fontes de uma casa só, que não repetem o nome dela em cada evento.
CASA_DA_FONTE = {"palacio_artes": "Palácio das Artes"}
# Quanto o contorno pode se afastar do original, em metros.
TOLERANCIA = 10
# Um bairro com menos que isso numa região só fica dividido entre duas.
QUASE_TODO = 0.9
# As cidades vizinhas que aparecem na agenda, escritas como um pedaço do endereço.
MUNICIPIOS = (
    "Betim", "Brumadinho", "Caeté", "Contagem", "Ibirité", "Lagoa Santa", "Nova Lima",
    "Pedro Leopoldo", "Raposos", "Ribeirão das Neves", "Rio Acima", "Sabará", "Santa Luzia",
    "Sete Lagoas", "Vespasiano",
)  # fmt: skip
# O mesmo bairro com outra grafia, na agenda ou na boca do povo.
APELIDOS = {
    "hipercentro": "centro",
    "industrias i": "bairro das industrias i",
    "industrias i barreiro": "bairro das industrias i",
    "regina": "lindeia",
    "santa teresa": "santa tereza",
    "sao luis": "sao luiz",
    "vila santa rita": "santa rita",
    "vila santa rita de cassia": "santa rita de cassia",
}

Ponto = tuple[float, float]


@dataclass(frozen=True)
class Territorio:
    """Uma linha de `item_territorio`. Sem região: em BH, mas não se sabe onde."""

    municipio: str
    regiao: str | None = None
    bairro: str | None = None


# Consulta -----------------------------------------------------------------------------------


@cache
def _base() -> dict[str, Any]:
    return json.loads(BASE.read_text("utf-8"))


@cache
def _casas() -> list[tuple[re.Pattern, list[Territorio]]]:
    return ler_casas()


def ler_casas(caminho: Path = CASAS) -> list[tuple[re.Pattern, list[Territorio]]]:
    casas = []
    for c in yaml.safe_load(caminho.read_text("utf-8"))["casas"]:
        municipio = c.get("municipio", BH)
        regiao = c.get("regiao")
        if municipio == BH and regiao not in REGIOES:
            raise ValueError(f"{c['casa']}: região desconhecida, {regiao!r}")
        casas.append(
            (
                re.compile(rf"\b(?:{c.get('procurar') or re.escape(c['casa'])})(?!\w)", re.I),
                [Territorio(municipio, regiao, c.get("bairro"))],
            )
        )
    return casas


def dentro(ponto: Ponto, anel: list[list[float]]) -> bool:
    x, y = ponto
    par = False
    for i, (x1, y1) in enumerate(anel):
        x2, y2 = anel[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            par = not par
    return par


def regiao_do_ponto(ponto: Ponto) -> str | None:
    """`ponto` em metros, UTM 23S (EPSG:31983), como a Prefeitura publica."""
    return _procurar(ponto, _base()["regioes"])


def _procurar(ponto: Ponto, regioes: dict[str, dict]) -> str | None:
    for nome, regiao in regioes.items():
        # Um furo conta como mais um anel: quem está nele está dentro de dois.
        if sum(dentro(ponto, anel) for anel in regiao["aneis"]) % 2:
            return nome
    return None


def territorios(evento: dict[str, Any], casa: str | None = None) -> list[Territorio]:
    """Onde o evento acontece. Um que passa por três lugares devolve os três.

    Vale, nesta ordem: o ponto no mapa, a casa conhecida e o bairro do endereço."""
    local = evento.get("local") or ""
    if ponto := evento.get("ponto"):
        if regiao := regiao_do_ponto(tuple(ponto)):
            return [Territorio(BH, regiao, evento.get("bairro"))]
    achados = []
    so_o_nome = False
    for linha in local.splitlines():
        # Um lugar por linha, ou o nome numa linha e o endereço dele na outra.
        if so_o_nome and _RUA.match(linha.strip()):
            so_o_nome = False
            continue
        novos = _na_linha(linha)
        so_o_nome = bool(novos) and not re.search(r"\d", linha)
        achados += novos
    achados = achados or _na_linha(casa or "") or _casa_conhecida(evento.get("titulo") or "")
    return list(dict.fromkeys(achados))


_RUA = re.compile(
    r"(?:Rua|R\.|Avenida|Av\.?|Praça|Pça\.?|Alameda|Al\.|Rodovia|BR|Estrada|Travessa)[\s-]", re.I
)


def _casa_conhecida(texto: str) -> list[Territorio]:
    return next((onde for padrao, onde in _casas() if padrao.search(texto)), [])


# "Rua da Bahia, 2.244 - Lourdes" são três pedaços; "BR-356", um só.
_PEDACOS = re.compile(r"[,|;:()/\n]|\s[-–—]\s?|\s?[-–—]\s")
_SOBRA = re.compile(r"^(?:no |na )?bairro\s+|\s*(?:\bMG\b|\d{5}-?\d{3})\s*$", re.I)


def _na_linha(linha: str) -> list[Territorio]:
    if conhecida := _casa_conhecida(linha):
        return conhecida
    pedacos = [_SOBRA.sub("", p.strip()).strip(" .") for p in _PEDACOS.split(linha)]
    cidade = next((m for p in reversed(pedacos) for m in MUNICIPIOS if _igual(p, m)), None)
    if cidade:
        antes = [p for p in pedacos[1:] if p and not _igual(p, cidade) and not re.search(r"\d", p)]
        return [Territorio(cidade, None, antes[-1] if antes else None)]
    # O bairro vem no fim: "Praça da Pampulha - Rua Versília, s/n - Pampulha".
    for pedaco in reversed(pedacos):
        if achado := bairro(pedaco):
            return [Territorio(BH, achado["regiao"], achado["nome"])]
    # "Av. Presidente Carlos Luz - Pampulha": a região, sem o bairro.
    ids = (_id(p) for p in reversed(pedacos))
    return next(([Territorio(BH, id_)] for id_ in ids if id_ in REGIOES), [])


def _igual(a: str, b: str) -> bool:
    return normalizar(a) == normalizar(b)


def bairro(nome: str) -> dict[str, Any] | None:
    chave = normalizar(nome.replace("’", "'"))
    return _base()["bairros"].get(APELIDOS.get(chave, chave))


def para_o_site(onde: list[Territorio]) -> dict[str, Any]:
    """Os campos do evento no radar.json."""
    regioes = [ENTORNO if t.municipio != BH else t.regiao for t in onde]
    return {
        "regioes": list(dict.fromkeys(r for r in regioes if r)),
        "bairro": onde[0].bairro if len(onde) == 1 else None,
        "municipio": onde[0].municipio if len(onde) == 1 and onde[0].municipio != BH else None,
    }


def catalogo() -> list[dict[str, Any]]:
    """As regiões para o site montar o filtro, com os moradores de cada uma."""
    dados = _base()["regioes"]
    return [
        {"id": id_, "nome": nome, "moradores": dados[id_]["moradores"]}
        for id_, nome in REGIOES.items()
    ]


def relatorio(eventos: list[dict[str, Any]]) -> str:
    """Quantos rolês em cada região, ao todo e por 100 mil moradores.

    Um evento que passa por duas regiões conta nas duas."""
    n = Counter(r for e in eventos for r in e.get("regioes") or ["?"])
    linhas_ = ["| Região | Rolês | Por 100 mil moradores |", "| --- | ---: | ---: |"]
    for r in sorted(catalogo(), key=lambda r: -n[r["id"]]):
        taxa = f"{100_000 * n[r['id']] / r['moradores']:.1f}".replace(".", ",")
        linhas_.append(f"| {r['nome']} | {n[r['id']]} | {taxa} |")
    linhas_.append(f"| Fora de BH | {n[ENTORNO]} | – |")
    linhas_.append(f"| Sem lugar definido | {n['?']} | – |")
    return "\n".join(linhas_)


# Banco --------------------------------------------------------------------------------------


def sincronizar(conn: psycopg.Connection) -> int:
    """Põe em `item_territorio` a região dos eventos. Devolve quantos mudaram.

    Refaz a conta de todos: um bairro ou uma casa que entra na lista corrige também os antigos."""
    linhas_ = conn.execute(
        """
        select i.id, i.source_id, r.payload,
               coalesce((select array_agg(array[t.municipio, t.regional, t.bairro] order by t.id)
                         from civico.item_territorio t where t.item_id = i.id), '{}')
        from civico.item i
        join lateral (
          select payload from civico.raw_item
          where source_id = i.source_id and url = i.url
          order by coletado_em desc, id desc limit 1
        ) r on true
        where i.tipo = 'evento'
        """
    ).fetchall()
    mudaram = 0
    for item, fonte, payload, atual in linhas_:
        novo = [
            [t.municipio, REGIOES.get(t.regiao or ""), t.bairro]
            for t in territorios(payload or {}, CASA_DA_FONTE.get(fonte))
        ]
        if novo == [list(t) for t in atual]:
            continue
        with conn.transaction():
            conn.execute("delete from civico.item_territorio where item_id = %s", (item,))
            for municipio, regional, nome in novo:
                conn.execute(
                    """insert into civico.item_territorio (item_id, municipio, regional, bairro)
                       values (%s, %s, %s, %s) on conflict do nothing""",
                    (item, municipio, regional, nome),
                )
        mudaram += 1
    return mudaram


# Carga --------------------------------------------------------------------------------------


def _id(nome: str) -> str:
    return normalizar(nome.replace("-", " ")).replace(" ", "-")


def montar(regionais: dict, bairros: dict, populacao: dict, lido_em: str) -> dict[str, Any]:
    moradores = Counter()
    for f in populacao["features"]:
        moradores[_id(f["properties"]["NOME"])] += f["properties"]["POPULACAO"] or 0
    regioes = {}
    for f in regionais["features"]:
        nome = _id(f["properties"]["NOME"])
        aneis = [_enxuto(anel) for anel in linhas(f["geometry"])]
        regioes[nome] = {"moradores": moradores[nome], "aneis": aneis}
    if regioes.keys() != REGIOES.keys():
        raise ValueError(f"As regiões mudaram: {sorted(regioes)}")

    lista = {}
    for f in bairros["features"]:
        nome = f["properties"]["NOME"].strip()
        partes = _divisao(max((_enxuto(a) for a in linhas(f["geometry"])), key=len), regioes)
        if not partes:
            continue
        maior, parte = partes.most_common(1)[0]
        dados = {"nome": nome, "regiao": maior}
        if parte / partes.total() < QUASE_TODO:
            dados["dividido"] = [r for r, n in partes.most_common() if n / partes.total() >= 0.1]
        lista[normalizar(nome)] = dados
    return {
        "fonte": "Prefeitura de Belo Horizonte (BHMap, IDE-BHGEO); moradores do Censo 2022",
        "lido_em": lido_em,
        "regioes": dict(sorted(regioes.items())),
        "bairros": dict(sorted(lista.items())),
    }


def _enxuto(anel: list) -> list[list[int]]:
    """Douglas-Peucker precisa de um traço aberto: o anel é cortado em dois."""
    pontos = [(p[0], p[1]) for p in anel]
    meio = len(pontos) // 2
    metades = simplificar(pontos[: meio + 1], TOLERANCIA)[:-1] + simplificar(
        pontos[meio:], TOLERANCIA
    )
    return [[round(x), round(y)] for x, y in metades]


def _divisao(anel: list[list[int]], regioes: dict[str, dict], lado: int = 10) -> Counter:
    """Quanto do bairro cai em cada região, por uma grade de pontos."""
    xs, ys = [p[0] for p in anel], [p[1] for p in anel]
    # Só as regiões que encostam no bairro: conferir as dez, ponto a ponto, leva minutos.
    perto = {
        nome: r
        for nome, r in regioes.items()
        if min(p[0] for a in r["aneis"] for p in a) <= max(xs)
        and max(p[0] for a in r["aneis"] for p in a) >= min(xs)
        and min(p[1] for a in r["aneis"] for p in a) <= max(ys)
        and max(p[1] for a in r["aneis"] for p in a) >= min(ys)
    }
    partes: Counter = Counter()
    for i in range(lado):
        for j in range(lado):
            ponto = (
                min(xs) + (i + 0.5) * (max(xs) - min(xs)) / lado,
                min(ys) + (j + 0.5) * (max(ys) - min(ys)) / lado,
            )
            if dentro(ponto, anel) and (regiao := _procurar(ponto, perto)):
                partes[regiao] += 1
    return partes


def main() -> None:
    cliente = ClienteEducado()
    camadas = [
        baixar(cliente, c) for c in ("REGIONAL", "BAIRRO_POPULAR", "POP_DOMIC_REGIONAL_2022")
    ]
    dados = montar(*camadas, datetime.now(BRASILIA).date().isoformat())
    BASE.write_text(json.dumps(dados, ensure_ascii=False, separators=(",", ":")), "utf-8")
    divididos = sum("dividido" in b for b in dados["bairros"].values())
    print(f"{len(dados['bairros'])} bairros, {divididos} divididos entre regiões, em {BASE}")


if __name__ == "__main__":
    main()
