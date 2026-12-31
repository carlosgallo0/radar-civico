"""O mapa de votos de BH: as células dos locais de votação e os votos de cada uma.

É a receita do Anexo A de docs/modulo_camara_votos.md, no padrão do repositório (sem pandas, lendo
o CSV aos poucos). Uma **célula** é um ou mais locais de votação no mesmo ponto e a área mais
próxima deles (Voronoi recortado no limite da cidade). Mostra onde as pessoas votam, não onde
moram; a menor unidade é o local, nunca a seção.

Grava em `site/public/eleicoes/bh-2024-vereador/`:

- `celulas.geojson`: a forma de cada célula, os locais, o bairro e os eleitores;
- `votos.json`: válidos, brancos e nulos por célula, os votos de cada partido (com os de legenda)
  e de cada candidato, e o `resumo` com os números de controle.

Eleição é dado parado: roda à mão, uma vez por eleição. Os arquivos brutos (uns 330 MB) não
entram no repositório. Se os números de controle (seção 5.3 do dossiê) não baterem, para sem
gravar nada: diferença pede conferência, não ajuste forçado.

Uso: uv run python -m pipeline.mapa_votos [pasta com os .zip e o bh_ibge.geojson já baixados]
"""

import csv
import io
import json
import statistics
import sys
import unicodedata
import zipfile
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import IO, Any

import shapely
from pyproj import Transformer
from shapely import MultiPoint, Point, Polygon, voronoi_polygons
from shapely.geometry import mapping, shape
from shapely.geometry.base import BaseGeometry
from shapely.ops import nearest_points

from connectors.http import ClienteEducado
from pipeline.composicao import Partidos

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "site" / "public" / "eleicoes" / "bh-2024-vereador"
TSE = "https://cdn.tse.jus.br/estatistica/sead/odsele"
ARQUIVOS = {
    "locais": f"{TSE}/eleitorado_locais_votacao/eleitorado_local_votacao_2024.zip",
    "locais_2026": f"{TSE}/eleitorado_locais_votacao/eleitorado_local_votacao_2026.zip",
    "votos": f"{TSE}/votacao_secao/votacao_secao_2024_MG.zip",
    "candidatos": f"{TSE}/consulta_cand/consulta_cand_2024.zip",
}
LIMITE = (
    "https://servicodados.ibge.gov.br/api/v3/malhas/municipios/3106200"
    "?formato=application/vnd.geo+json&qualidade=maxima"
)
BH = "41238"  # código do TSE; o do IBGE é 3106200
ELEICAO = "2024-10-06"
BRANCO, NULO = "95", "96"
# SIRGAS 2000 em graus ↔ UTM 23S em metros (EPSG:31983): Voronoi e áreas pedem metros.
_IDA = Transformer.from_crs(4674, 31983, always_xy=True).transform
_VOLTA = Transformer.from_crs(31983, 4674, always_xy=True).transform
# Quem caiu fora do limite por erro de coordenada volta para 30 m dentro dele.
PARA_DENTRO = 30

# Seção 5.3 do dossiê: vereador em BH, 1º turno de 2024 (conferido em 30/12/2026).
CONTROLE: dict[str, Any] = {
    "zonas": 18,
    "secoes": 4859,
    "locais": 439,
    "celulas": 436,
    "eleitores": 1_992_984,
    "validos": 1_207_970,
    "brancos": 114_946,
    "nulos": 81_369,
    "eleitos": 41,
    "mais_votados": [
        {"nome": "PABLO ALMEIDA", "votos": 39_960},
        {"nome": "PROFESSORA MARLI", "votos": 23_773},
        {"nome": "IZA LOURENÇA", "votos": 21_485},
    ],
    "celulas_lideradas": {"PL": 169, "PSD": 39, "Novo": 29},
    "santo_antonio": {"locais": 4, "eleitores": 14_992},
    "em_2026": {"locais": 446, "secoes": 5059, "eleitores": 1_961_282},
}


# Leitura ---------------------------------------------------------------------------------------


def abrir(arquivo: zipfile.ZipFile) -> IO[bytes]:
    """O CSV de dentro do .zip: o de MG, quando o TSE separa por estado."""
    csvs = [n for n in arquivo.namelist() if n.lower().endswith(".csv")]
    nome = next((n for n in csvs if n.endswith("_MG.csv")), None) or next(
        n for n in csvs if "_BR" not in n
    )
    return arquivo.open(nome)


def linhas_de_bh(bruto: IO[bytes], campo: str = "CD_MUNICIPIO") -> Iterator[dict[str, str]]:
    """As linhas de BH, em Latin-1 e separadas por ";". O arquivo de votos tem 1,1 GB: a linha só
    é desmontada se o código de BH aparece nela."""
    texto = io.TextIOWrapper(bruto, encoding="latin-1", newline="")
    cabecalho = next(csv.reader([next(texto)], delimiter=";"))
    i = cabecalho.index(campo)
    for linha in texto:
        if BH not in linha:
            continue
        valores = next(csv.reader([linha], delimiter=";"))
        if valores[i].lstrip("0") == BH:
            yield dict(zip(cabecalho, valores, strict=True))


def _n(valor: str) -> str:
    """Zona e local sem zeros à esquerda: "0033" e "33" são a mesma zona."""
    return str(int(valor))


def _coordenada(valor: str) -> float | None:
    """Ponto em 2024, vírgula em 2026; ausente vem como -1."""
    numero = float(valor.replace(",", "."))
    return None if numero == -1 else numero


def _reprojetar(geometria: BaseGeometry, para: Any) -> BaseGeometry:
    return shapely.transform(geometria, lambda x, y: para(x, y), interleaved=False)


def _sem_acento(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().upper().strip()


# Locais ----------------------------------------------------------------------------------------


@dataclass
class Local:
    zona: str
    numero: str
    nome: str
    bairro: str
    lat: float | None
    lon: float | None
    secoes: dict[str, int] = field(default_factory=dict)
    x: float = 0.0
    y: float = 0.0

    @property
    def chave(self) -> tuple[str, str]:
        return (self.zona, self.numero)

    @property
    def eleitores(self) -> int:
        return sum(self.secoes.values())


def ler_locais(linhas: Iterable[dict[str, str]]) -> dict[tuple[str, str], Local]:
    """Um local por zona e número, com as seções e os eleitores do 1º turno. O arquivo repete
    cada seção no 2º turno: sem o filtro, tudo dobra."""
    locais: dict[tuple[str, str], Local] = {}
    for linha in linhas:
        if linha["NR_TURNO"] != "1":
            continue
        chave = (_n(linha["NR_ZONA"]), _n(linha["NR_LOCAL_VOTACAO"]))
        local = locais.get(chave)
        if local is None:
            local = locais[chave] = Local(
                *chave,
                nome=linha["NM_LOCAL_VOTACAO"],
                bairro=linha["NM_BAIRRO"],
                lat=_coordenada(linha["NR_LATITUDE"]),
                lon=_coordenada(linha["NR_LONGITUDE"]),
            )
        local.secoes[_n(linha["NR_SECAO"])] = int(linha["QT_ELEITOR_SECAO"])
    return locais


def completar_coordenadas(
    locais: dict[tuple[str, str], Local], de_2026: dict[tuple[str, str], Local]
) -> int:
    """Em 2024, 10 locais vêm sem coordenada. Completa com 2026, só se a escola for a mesma."""
    completados = 0
    for local in locais.values():
        if local.lat is not None and local.lon is not None:
            continue
        outro = de_2026.get(local.chave)
        if outro and outro.nome == local.nome and outro.lat is not None:
            local.lat, local.lon = outro.lat, outro.lon
            completados += 1
    faltam = [f"{x.nome} ({x.zona}/{x.numero})" for x in locais.values() if x.lat is None]
    if faltam:
        raise ValueError(f"Local sem coordenada, resolver à mão: {', '.join(faltam)}")
    return completados


def ler_limite(geojson: dict[str, Any]) -> Polygon:
    """O limite de BH (IBGE), em metros."""
    contorno = _reprojetar(shape(geojson["features"][0]["geometry"]), _IDA).buffer(0)
    return contorno.simplify(8)


def projetar(locais: Iterable[Local], limite: BaseGeometry) -> int:
    """Passa os locais para metros e puxa para dentro do limite quem caiu fora (4 locais, por
    até 515 m). Devolve quantos foram puxados."""
    dentro = limite.buffer(-PARA_DENTRO)
    puxados = 0
    for local in locais:
        ponto = Point(_IDA(local.lon, local.lat))
        if not limite.contains(ponto):
            ponto = nearest_points(dentro, ponto)[0]
            puxados += 1
        local.x, local.y = round(ponto.x, 1), round(ponto.y, 1)
    return puxados


# Células ---------------------------------------------------------------------------------------


@dataclass
class Celula:
    id: int
    x: float
    y: float
    locais: list[Local]
    forma: BaseGeometry | None = None

    @property
    def eleitores(self) -> int:
        return sum(local.eleitores for local in self.locais)


def montar_celulas(locais: Iterable[Local], limite: BaseGeometry) -> list[Celula]:
    """Locais no mesmo ponto viram uma célula só; cada célula fica com a área mais próxima dela,
    recortada no limite. As áreas somadas dão a cidade inteira."""
    por_ponto: dict[tuple[float, float], list[Local]] = defaultdict(list)
    for local in locais:
        por_ponto[(local.x, local.y)].append(local)
    celulas = [
        Celula(i, x, y, sorted(grupo, key=lambda local: local.chave))
        for i, ((x, y), grupo) in enumerate(sorted(por_ponto.items()))
    ]
    pontos = MultiPoint([(c.x, c.y) for c in celulas])
    areas = voronoi_polygons(pontos, extend_to=limite.buffer(5000), ordered=True).geoms
    for celula, area in zip(celulas, areas, strict=True):
        celula.forma = area.intersection(limite)
    soma = sum(c.forma.area for c in celulas)
    if abs(soma / limite.area - 1) > 1e-6:
        raise ValueError(f"As células cobrem {soma / limite.area:.6f} da cidade, e não 1")
    return celulas


def _graus(geometria: BaseGeometry) -> dict[str, Any]:
    """De volta para graus, com 5 casas (cerca de 1 m)."""

    def arredondar(c: Any) -> Any:
        if isinstance(c[0], float):
            return [round(c[0], 5), round(c[1], 5)]
        return [arredondar(k) for k in c]

    g = mapping(_reprojetar(geometria, _VOLTA))
    return {"type": g["type"], "coordinates": arredondar(g["coordinates"])}


def celulas_geojson(celulas: list[Celula]) -> dict[str, Any]:
    feicoes = []
    for c in celulas:
        lon, lat = _VOLTA(c.x, c.y)
        feicoes.append(
            {
                "type": "Feature",
                "id": c.id,
                "geometry": _graus(c.forma),
                "properties": {
                    "locais": [local.nome for local in c.locais],
                    "bairro": c.locais[0].bairro,
                    "eleitores": c.eleitores,
                    "ponto": [round(lon, 5), round(lat, 5)],
                },
            }
        )
    return {"type": "FeatureCollection", "features": feicoes}


# Votos -----------------------------------------------------------------------------------------


@dataclass
class Candidato:
    nome: str
    numero: str
    partido: str
    situacao: str
    # "f" ou "m", do TSE: o site escreve "eleita" e "eleito".
    genero: str = ""


def ler_candidatos(
    linhas: Iterable[dict[str, str]], partidos: Partidos
) -> tuple[dict[str, Candidato], dict[str, str]]:
    """Os candidatos a vereador em BH, por SQ_CANDIDATO, e a sigla de cada número de partido.
    O arquivo de votos traz o nome civil; o de urna sai daqui."""
    candidatos: dict[str, Candidato] = {}
    siglas: dict[str, str] = {}
    for linha in linhas:
        if linha["DS_CARGO"].upper() != "VEREADOR" or linha["SQ_CANDIDATO"] in candidatos:
            continue
        sigla = partidos.sigla(linha["SG_PARTIDO"]) or linha["SG_PARTIDO"]
        siglas[linha["NR_PARTIDO"]] = sigla
        situacao = linha["DS_SIT_TOT_TURNO"].upper()
        candidatos[linha["SQ_CANDIDATO"]] = Candidato(
            nome=linha["NM_URNA_CANDIDATO"],
            numero=linha["NR_CANDIDATO"],
            partido=sigla,
            situacao="eleito"
            if situacao.startswith("ELEITO")
            else "suplente"
            if situacao == "SUPLENTE"
            else "não eleito",
            genero=linha.get("DS_GENERO", "").strip().lower()[:1],
        )
    return candidatos, siglas


@dataclass
class Apuracao:
    celulas: int
    validos: list[int] = field(init=False)
    brancos: list[int] = field(init=False)
    nulos: list[int] = field(init=False)
    # Por número de partido (os 2 primeiros dígitos, com o voto de legenda) e por candidato.
    partidos: dict[str, Counter[int]] = field(default_factory=lambda: defaultdict(Counter))
    candidatos: dict[str, Counter[int]] = field(default_factory=lambda: defaultdict(Counter))
    secoes: set[tuple[str, str]] = field(default_factory=set)

    def __post_init__(self) -> None:
        self.validos, self.brancos, self.nulos = ([0] * self.celulas for _ in range(3))


def apurar(
    linhas: Iterable[dict[str, str]], celula_de: dict[tuple[str, str], int], celulas: int
) -> Apuracao:
    """Os votos para vereador no 1º turno, somados por célula pela chave zona + local."""
    apuracao = Apuracao(celulas)
    for linha in linhas:
        if linha["NR_TURNO"] != "1" or linha["DS_CARGO"].upper() != "VEREADOR":
            continue
        chave = (_n(linha["NR_ZONA"]), _n(linha["NR_LOCAL_VOTACAO"]))
        if chave not in celula_de:
            raise ValueError(f"Voto num local que não está no arquivo de locais: {chave}")
        c = celula_de[chave]
        apuracao.secoes.add((chave[0], _n(linha["NR_SECAO"])))
        votos, numero = int(linha["QT_VOTOS"]), linha["NR_VOTAVEL"]
        if numero == BRANCO:
            apuracao.brancos[c] += votos
        elif numero == NULO:
            apuracao.nulos[c] += votos
        else:
            apuracao.validos[c] += votos
            apuracao.partidos[numero[:2]][c] += votos
            if len(numero) == 5:
                apuracao.candidatos[linha["SQ_CANDIDATO"]][c] += votos
    return apuracao


def _pares(contagem: Counter[int]) -> list[list[int]]:
    return [[c, q] for c, q in sorted(contagem.items())]


def votos_json(
    apuracao: Apuracao, candidatos: dict[str, Candidato], siglas: dict[str, str]
) -> dict[str, Any]:
    sem_ficha = set(apuracao.candidatos) - set(candidatos)
    if sem_ficha:
        raise ValueError(f"Votos de candidatos fora do arquivo de candidatos: {sorted(sem_ficha)}")
    return {
        "validos": apuracao.validos,
        "brancos": apuracao.brancos,
        "nulos": apuracao.nulos,
        "partidos": {
            siglas.get(n, n): _pares(contagem) for n, contagem in sorted(apuracao.partidos.items())
        },
        "candidatos": {
            sq: {
                "nome": candidatos[sq].nome,
                "numero": candidatos[sq].numero,
                "partido": candidatos[sq].partido,
                "situacao": candidatos[sq].situacao,
                "genero": candidatos[sq].genero,
                "votos": _pares(contagem),
            }
            for sq, contagem in sorted(apuracao.candidatos.items())
        },
    }


# Conferência -----------------------------------------------------------------------------------


def resumir(
    locais: dict[tuple[str, str], Local],
    de_2026: dict[tuple[str, str], Local],
    celulas: list[Celula],
    apuracao: Apuracao,
    candidatos: dict[str, Candidato],
    siglas: dict[str, str],
    ajustes: dict[str, int],
) -> dict[str, Any]:
    totais = {sq: sum(c.values()) for sq, c in apuracao.candidatos.items()}
    lider: Counter[str] = Counter()
    fatias, empates = [], []
    for c in range(len(celulas)):
        votos = {n: apuracao.partidos[n][c] for n in sorted(apuracao.partidos)}
        maior = max(votos.values())
        primeiros = [n for n, q in votos.items() if q == maior]
        # Empate vai para o menor número, como na receita do dossiê, só para o total ser
        # comparável com o controle. O empate fica registrado para o mapa mostrar como empate.
        lider[siglas.get(primeiros[0], primeiros[0])] += 1
        if len(primeiros) > 1:
            empates.append({"celula": c, "partidos": [siglas.get(n, n) for n in primeiros]})
        fatias.append(maior / apuracao.validos[c])
    santo_antonio = [x for x in locais.values() if _sem_acento(x.bairro) == "SANTO ANTONIO"]
    return {
        "zonas": len({x.zona for x in locais.values()}),
        "secoes": sum(len(x.secoes) for x in locais.values()),
        "locais": len(locais),
        "celulas": len(celulas),
        "eleitores": sum(x.eleitores for x in locais.values()),
        "validos": sum(apuracao.validos),
        "brancos": sum(apuracao.brancos),
        "nulos": sum(apuracao.nulos),
        "eleitos": sum(1 for c in candidatos.values() if c.situacao == "eleito"),
        "mais_votados": [
            {"nome": candidatos[sq].nome, "votos": v}
            for sq, v in sorted(totais.items(), key=lambda t: -t[1])[:3]
        ],
        "celulas_lideradas": dict(lider.most_common()),
        "empates": empates,
        "santo_antonio": {
            "locais": len(santo_antonio),
            "eleitores": sum(x.eleitores for x in santo_antonio),
        },
        "em_2026": {
            "locais": len(de_2026),
            "secoes": sum(len(x.secoes) for x in de_2026.values()),
            "eleitores": sum(x.eleitores for x in de_2026.values()),
        },
        "fatia_mediana_do_lider": round(statistics.median(fatias) * 100, 1),
        "secoes_com_voto": len(apuracao.secoes),
        **ajustes,
    }


def conferir(resumo: dict[str, Any], controle: dict[str, Any] = CONTROLE) -> list[str]:
    """O que não bate com os números de controle. Nos dicionários, só as chaves do controle."""
    diferencas = []
    for chave, esperado in controle.items():
        achado = resumo.get(chave)
        if isinstance(esperado, dict) and isinstance(achado, dict):
            achado = {k: achado.get(k) for k in esperado}
        if achado != esperado:
            diferencas.append(f"{chave}: esperado {esperado}, achado {achado}")
    return diferencas


# Montagem --------------------------------------------------------------------------------------


def montar(
    linhas_locais: Iterable[dict[str, str]],
    linhas_locais_2026: Iterable[dict[str, str]],
    linhas_votos: Iterable[dict[str, str]],
    linhas_candidatos: Iterable[dict[str, str]],
    limite: BaseGeometry,
    partidos: Partidos,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """O geojson das células e o json dos votos, com o resumo para conferir."""
    locais = ler_locais(linhas_locais)
    de_2026 = ler_locais(linhas_locais_2026)
    completados = completar_coordenadas(locais, de_2026)
    puxados = projetar(locais.values(), limite)
    celulas = montar_celulas(locais.values(), limite)
    celula_de = {local.chave: c.id for c in celulas for local in c.locais}
    apuracao = apurar(linhas_votos, celula_de, len(celulas))
    candidatos, siglas = ler_candidatos(linhas_candidatos, partidos)
    ajustes = {"coordenadas_de_2026": completados, "puxados_para_dentro": puxados}
    resumo = resumir(locais, de_2026, celulas, apuracao, candidatos, siglas, ajustes)
    votos = {
        "eleicao": ELEICAO,
        "cargo": "vereador",
        "turno": 1,
        "fontes": {**ARQUIVOS, "limite": LIMITE},
        "resumo": resumo,
        **votos_json(apuracao, candidatos, siglas),
    }
    return celulas_geojson(celulas), votos


def baixar(pasta: Path | None) -> tuple[dict[str, zipfile.ZipFile], dict[str, Any]]:
    if pasta:
        arquivos = {k: zipfile.ZipFile(pasta / u.rsplit("/", 1)[-1]) for k, u in ARQUIVOS.items()}
        return arquivos, json.loads((pasta / "bh_ibge.geojson").read_text(encoding="utf-8"))
    cliente = ClienteEducado()
    arquivos = {
        k: zipfile.ZipFile(io.BytesIO(cliente.obter(u, maximo=400_000_000)))
        for k, u in ARQUIVOS.items()
    }
    return arquivos, json.loads(cliente.obter(LIMITE))


def main(argv: list[str]) -> None:
    arquivos, limite = baixar(Path(argv[0]) if argv else None)
    celulas, votos = montar(
        linhas_de_bh(abrir(arquivos["locais"])),
        linhas_de_bh(abrir(arquivos["locais_2026"])),
        linhas_de_bh(abrir(arquivos["votos"])),
        linhas_de_bh(abrir(arquivos["candidatos"]), campo="SG_UE"),
        ler_limite(limite),
        Partidos.carregar(),
    )
    print(json.dumps(votos["resumo"], ensure_ascii=False, indent=1))
    diferencas = conferir(votos["resumo"])
    if diferencas:
        print("Os números de controle não bateram; nada foi gravado:", *diferencas, sep="\n- ")
        sys.exit(1)
    SAIDA.mkdir(parents=True, exist_ok=True)
    for nome, dado in (("celulas.geojson", celulas), ("votos.json", votos)):
        texto = json.dumps(dado, ensure_ascii=False, separators=(",", ":"))
        (SAIDA / nome).write_text(texto + "\n", encoding="utf-8", newline="\n")
    print(f"Conferido. {votos['resumo']['celulas']} células em {SAIDA}")


if __name__ == "__main__":
    main(sys.argv[1:])
