"""As casas da agenda no mapa: endereço, bairro, regional e ponto de cada uma.

Lê as casas de `site/src/data/radar.json` (as mesmas da gaveta Onde), junta com o que já está em
`docs/casas.yaml` e procura o ponto de quem ainda não tem. Primeiro o endereço, na base de
endereços da Prefeitura (camada `ENDERECO` do BHMap); depois o cadastro de equipamentos culturais
(`EQUIPAMENTOS_CULTURAIS`), pelo nome. O que não achar fica sem ponto, para conferir à mão.

O arquivo é a verdade: o que foi corrigido à mão nele nunca é sobrescrito. No fim, refaz o desenho
do mapa (`site/src/lib/contorno.json`, por `pipeline/contorno.py`). Não é recorrente: roda à mão
quando aparecer casa nova na agenda (ADR 0021).

Uso: uv run python -m pipeline.mapa_casas
"""

import json
import re
import statistics
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any, NamedTuple
from urllib.parse import quote

import yaml

from connectors.http import ClienteEducado
from connectors.leis import BRASILIA
from pipeline import contorno, cultura
from pipeline.bacias import ler_json

RAIZ = Path(__file__).resolve().parents[1]
CASAS = RAIZ / "docs/casas.yaml"
RADAR = RAIZ / "site/src/data/radar.json"
WFS = (
    "https://bhmap.pbh.gov.br/v2/api/idebhgeo/wfs?service=WFS&version=2.0.0&request=GetFeature"
    "&outputFormat=application/json&typeNames=ide_bhgeo:{}"
)
CAMPOS = (
    "NOME_LOGRADOURO,DESC_TIPO_LOGRADOURO,NUMERO_IMOVEL,NOME_BAIRRO_POPULAR,NOME_REGIONAL,GEOMETRIA"
)
# Quanto o número vizinho pode ficar longe do pedido, quando o exato não está na base.
VIZINHANCA = 60
# As seções da agenda que contam programa, como em site/src/components/Agenda.astro.
SECOES = {"dia", "cartaz", "cinema", "carnaval"}
_NAO_E_LUGAR = re.compile(r"^(?:Rua|Av|Avenida|Alameda|Redes)\b")
_VIZINHAS = re.compile(
    r"\b(Nova Lima|Sabará|Contagem|Betim|Santa Luzia|Ribeirão das Neves|Lagoa Santa|Brumadinho)\b"
)

_TIPOS = {
    "rua": "RUA", "r": "RUA", "avenida": "AVENIDA", "av": "AVENIDA", "alameda": "ALAMEDA",
    "al": "ALAMEDA", "praca": "PRACA", "pca": "PRACA", "rodovia": "RODOVIA",
    "travessa": "TRAVESSA",
}  # fmt: skip
_ABREVIADOS = {"PROF": "PROFESSOR", "DR": "DOUTOR", "PRES": "PRESIDENTE", "STA": "SANTA"}
_ENDERECO = re.compile(
    r"^(?P<tipo>Rua|R\.|Avenida|Av\.?|Alameda|Al\.|Praça|Pça\.?|Rodovia|Travessa)\s+"
    r"(?P<nome>.+?),?\s+(?:n[º°o]\.?\s*)?(?P<numero>\d[\d.]*|s/n)\b"
    r"(?:\s*[-–—,]\s*(?:Bairro\s+)?(?P<bairro>[^-–—,|]+))?",
    re.I,
)
ORDEM = ("nome", "sigla", "endereco", "bairro", "regional", "utm", "ponto", "fora_do_mapa", "nota")
CABECALHO = """\
# As casas da agenda cultural no mapa da gaveta Onde (ADR 0021).
#
# Sai de `uv run python -m pipeline.mapa_casas`, que acrescenta as casas novas do radar.json e
# procura o ponto de quem não tem. O que for corrigido à mão aqui fica: o pipeline só preenche
# campo vazio.
#
# nome: como a agenda chama a casa (o "casa" do radar.json).
# sigla: a marca no mapa, só para as casas em destaque.
# endereco: "Rua da Bahia, 1201 - Centro".
# bairro, regional: como a base de endereços da Prefeitura diz.
# utm: [leste, norte] em metros (UTM 23S, EPSG:31983), como os mapas da água.
# ponto: de onde veio o utm. endereco (o número exato na base da Prefeitura), vizinho (o número
#   mais perto na mesma rua), logradouro (o meio da rua ou praça, quando não há número),
#   equipamento (o cadastro de equipamentos culturais), bairro (o meio do bairro, quando a rua
#   não está na base) ou mao (conferido à mão).
# fora_do_mapa: por que a casa não entra no mapa (outra cidade, não é um lugar).
"""


class Endereco(NamedTuple):
    tipo: str
    nome: str
    numero: int | None
    bairro: str | None


def sem_acento(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn"
    )


def separar(texto: str) -> Endereco | None:
    """ "Av. Afonso Pena, 1.537 - Centro" → AVENIDA, AFONSO PENA, 1537, Centro."""
    achado = _ENDERECO.match(texto.strip())
    if not achado:
        return None
    tipo = _TIPOS[sem_acento(achado["tipo"]).lower().rstrip(".")]
    palavras = sem_acento(achado["nome"]).upper().replace(".", " ").split()
    nome = " ".join(_ABREVIADOS.get(p, p) for p in palavras)
    numero = None if achado["numero"].lower() == "s/n" else int(achado["numero"].replace(".", ""))
    bairro = (achado["bairro"] or "").strip() or None
    return Endereco(tipo, nome, numero, bairro)


def _texto(valor: str) -> str:
    return valor.replace("'", "''")


def filtro(e: Endereco, parecido: bool = False) -> str:
    """O CQL do pedido à camada de endereços: a mesma rua, perto do número."""
    nome = (
        f"NOME_LOGRADOURO LIKE '%{_texto(e.nome)}%'"
        if parecido
        else (f"NOME_LOGRADOURO='{_texto(e.nome)}'")
    )
    partes = [f"DESC_TIPO_LOGRADOURO='{e.tipo}'", nome]
    if e.numero is not None:
        partes.append(f"NUMERO_IMOVEL BETWEEN {e.numero - VIZINHANCA} AND {e.numero + VIZINHANCA}")
    return " AND ".join(partes)


def filtro_do_bairro(bairro: str) -> str:
    return f"NOME_BAIRRO_POPULAR='{_texto(bairro)}'"


def _nome_proprio(texto: str | None) -> str | None:
    """A Prefeitura escreve a regional em caixa-alta: "CENTRO-SUL" → "Centro-Sul"."""
    if not texto:
        return None
    pequenas = {"da", "das", "de", "do", "dos", "e"}
    palavras = re.sub(r"[\wÀ-ÿ]+", lambda m: m.group(0).capitalize(), texto.lower())
    return re.sub(
        r"(?<=\s)[\wÀ-ÿ]+",
        lambda m: m.group(0).lower() if m.group(0).lower() in pequenas else m.group(0),
        palavras,
    )


def escolher(e: Endereco, features: list[dict[str, Any]]) -> dict[str, Any] | None:
    """O ponto do número pedido; sem ele, o do número mais perto; sem número, o meio da rua."""
    features = [f for f in features if f.get("geometry")]
    if not features:
        return None
    if e.numero is None:
        return meio(features, "logradouro")
    melhor = min(features, key=lambda f: abs(f["properties"]["NUMERO_IMOVEL"] - e.numero))
    props = melhor["properties"]
    x, y = melhor["geometry"]["coordinates"][:2]
    return {
        "bairro": props["NOME_BAIRRO_POPULAR"],
        "regional": _nome_proprio(props["NOME_REGIONAL"]),
        "utm": [round(x, 1), round(y, 1)],
        "ponto": "endereco" if props["NUMERO_IMOVEL"] == e.numero else "vizinho",
    }


def meio(features: list[dict[str, Any]], ponto: str) -> dict[str, Any] | None:
    """O meio de vários endereços: o de uma praça sem número, o de um bairro."""
    features = [f for f in features if f.get("geometry")]
    if not features:
        return None
    xs = [f["geometry"]["coordinates"][0] for f in features]
    ys = [f["geometry"]["coordinates"][1] for f in features]
    bairros = Counter(f["properties"]["NOME_BAIRRO_POPULAR"] for f in features)
    regionais = Counter(f["properties"]["NOME_REGIONAL"] for f in features)
    return {
        "bairro": bairros.most_common(1)[0][0],
        "regional": _nome_proprio(regionais.most_common(1)[0][0]),
        "utm": [round(statistics.median(xs), 1), round(statistics.median(ys), 1)],
        "ponto": ponto,
    }


def _palavras(nome: str) -> set[str]:
    curtas = {"de", "do", "da", "dos", "das", "e", "o", "a", "bh", "mg", "belo", "horizonte"}
    return {p for p in re.split(r"\W+", sem_acento(nome).lower()) if p and p not in curtas}


def equipamento(nome: str, equipamentos: list[dict[str, Any]]) -> dict[str, Any] | None:
    """O equipamento cultural da Prefeitura com o mesmo nome (todas as palavras da casa nele)."""
    procuradas = _palavras(nome)
    if len(procuradas) < 2:
        return None
    for f in equipamentos:
        if procuradas <= _palavras(f["properties"]["NOME"]):
            p = f["properties"]
            x, y = f["geometry"]["coordinates"][:2]
            tipo = (p.get("TIPO_LOGRADOURO") or "").capitalize()
            rua = _nome_proprio(p.get("LOGRADOURO"))
            numero = p.get("NUMERO")
            achado = {
                "bairro": _nome_proprio(p.get("NOME_BAIRRO_POPULAR")),
                "utm": [round(x, 1), round(y, 1)],
                "ponto": "equipamento",
            }
            if tipo and rua:
                achado["endereco"] = f"{tipo} {rua}, {numero}" if numero else f"{tipo} {rua}"
            return achado
    return None


def casas_da_agenda(radar: dict[str, Any]) -> dict[str, str | None]:
    """Cada casa da agenda com o endereço que ela mais traz, das que têm mais programa às outras."""
    contagem: Counter[str] = Counter()
    enderecos: defaultdict[str, Counter[str]] = defaultdict(Counter)
    for e in radar["eventos"]:
        nome = e["casa"] or (e["titulo"] if e["secao"] == "programacao" else None)
        # O mesmo acerto de nome da agenda, para um radar.json de antes de uma correção.
        nome = cultura.casa(nome) if nome else None
        if not nome or _NAO_E_LUGAR.match(nome):
            continue
        if e["secao"] in SECOES or e["secao"] == "programacao":
            contagem[nome] += 1 if e["secao"] in SECOES else 0
        if e.get("endereco"):
            enderecos[nome][e["endereco"]] += 1
    return {
        nome: (enderecos[nome].most_common(1)[0][0] if enderecos[nome] else None)
        for nome, _ in sorted(contagem.items(), key=lambda c: (-c[1], c[0]))
    }


Achar = Callable[[Endereco], dict[str, Any] | None]


def completar(
    casa: dict[str, Any], achar: Achar, equipamentos: list[dict[str, Any]]
) -> dict[str, Any]:
    """Preenche o que falta numa casa, sem mexer no que já está lá."""
    if casa.get("utm") or casa.get("fora_do_mapa"):
        return casa
    cidade = _VIZINHAS.search(casa.get("endereco") or "")
    if cidade:
        return {**casa, "fora_do_mapa": cidade.group(1)}
    achado = None
    separado = separar(casa["endereco"]) if casa.get("endereco") else None
    if separado:
        achado = achar(separado)
    if not achado:
        achado = equipamento(casa["nome"], equipamentos)
        # O endereço do cadastro, na base de endereços, dá o ponto exato e a regional.
        no_cadastro = separar(achado["endereco"]) if achado and achado.get("endereco") else None
        exato = achar(no_cadastro._replace(bairro=None)) if no_cadastro else None
        if exato and exato["ponto"] == "endereco":
            achado = {**achado, **exato}
    if not achado and casa.get("bairro"):
        achado = achar(Endereco("", "", None, casa["bairro"]))
    if not achado:
        return casa
    return {**casa, **{k: v for k, v in achado.items() if not casa.get(k)}}


def ordenar(casa: dict[str, Any]) -> dict[str, Any]:
    return {k: casa[k] for k in ORDEM if casa.get(k) is not None}


def montar(
    existentes: list[dict[str, Any]],
    da_agenda: dict[str, str | None],
    achar: Achar,
    equipamentos: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """As casas do arquivo, mais as novas da agenda, cada uma com o que deu para achar."""
    por_nome = {c["nome"]: dict(c) for c in existentes}
    for nome, endereco in da_agenda.items():
        casa = por_nome.setdefault(nome, {"nome": nome})
        if endereco and not casa.get("endereco"):
            casa["endereco"] = endereco
    prontas = (completar(c, achar, equipamentos) for c in por_nome.values())
    return sorted(map(ordenar, prontas), key=lambda c: sem_acento(c["nome"]).lower())


class _Fluxo(list):
    """Para o YAML escrever [leste, norte] numa linha só."""


yaml.SafeDumper.add_representer(
    _Fluxo, lambda d, v: d.represent_sequence("tag:yaml.org,2002:seq", v, flow_style=True)
)


def gravar(casas: list[dict[str, Any]], caminho: Path = CASAS) -> None:
    linhas = [{**c, "utm": _Fluxo(c["utm"])} if c.get("utm") else c for c in casas]
    corpo = yaml.safe_dump(
        {"casas": linhas}, allow_unicode=True, sort_keys=False, width=100, indent=2
    )
    caminho.write_text(CABECALHO + "\n" + corpo, encoding="utf-8")


def ler(caminho: Path = CASAS) -> list[dict[str, Any]]:
    if not caminho.exists():
        return []
    return (yaml.safe_load(caminho.read_text(encoding="utf-8")) or {}).get("casas") or []


def main() -> None:
    cliente = ClienteEducado()

    def pedir(cql: str) -> list[dict[str, Any]]:
        url = f"{WFS.format('ENDERECO')}&propertyName={CAMPOS}&count=300&CQL_FILTER={quote(cql)}"
        return ler_json(cliente.obter(url))["features"]

    def achar(e: Endereco) -> dict[str, Any] | None:
        for parecido in (False, True) if e.nome else ():
            achado = escolher(e, pedir(filtro(e, parecido)))
            if achado:
                return achado
        # A rua não está na base (é nova, ou é uma rodovia): vale o meio do bairro.
        return meio(pedir(filtro_do_bairro(e.bairro)), "bairro") if e.bairro else None

    equipamentos = ler_json(cliente.obter(WFS.format("EQUIPAMENTOS_CULTURAIS")))["features"]
    radar = json.loads(RADAR.read_text(encoding="utf-8"))
    casas = montar(ler(), casas_da_agenda(radar), achar, equipamentos)
    gravar(casas)
    desenho = contorno.gravar(cliente, casas, datetime.now(BRASILIA).date().isoformat())
    dentro = sum(c["dentro"] for c in desenho["casas"])
    print(f"mapa: {len(desenho['casas'])} casas, {dentro} dentro do Contorno")
    pontos = Counter(c.get("ponto", "sem ponto") for c in casas if not c.get("fora_do_mapa"))
    print(f"{len(casas)} casas: {dict(pontos)}")
    for c in casas:
        if not c.get("utm") and not c.get("fora_do_mapa"):
            print(f"  sem ponto: {c['nome']} ({c.get('endereco') or 'sem endereço'})")


if __name__ == "__main__":
    main()
