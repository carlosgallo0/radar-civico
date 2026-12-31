"""Escolas que surpreendem: a nota no Enem ao lado da renda dos alunos → site/src/lib/escolas.json.

Junta quatro bases do Inep: as notas do Enem dos dois últimos anos, o nível socioeconômico das
escolas, as matrículas do Censo Escolar e a nota do Saeb nas públicas. Para cada rede, uma reta diz
a nota que se espera para a renda dos alunos; surpreende a escola que passa dela com folga, nos
dois anos, em quase todas as provas e, nas estaduais, também no Saeb.

As linhas de aluno são somadas durante a leitura e nunca vão para o disco. O Inep já esconde o
código da escola com menos de dez participantes.

    uv run python -m pipeline.escolas   # uns 8 minutos, uma vez por ano
"""

import io
import json
import math
import re
import statistics
import struct
import zipfile
import zlib
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import inflate64
import openpyxl

from connectors.http import ClienteEducado
from connectors.leis import BRASILIA
from pipeline.territorios import DadosMudaram

SAIDA = Path(__file__).resolve().parents[1] / "site/src/lib/escolas.json"
BASE = "https://download.inep.gov.br"
ANOS = (2024, 2025)
ENEM = f"{BASE}/microdados/microdados_enem_{{}}.zip"
CENSO = f"{BASE}/dados_abertos/microdados_censo_escolar_{ANOS[-1]}_.zip"
INDICADORES = f"{BASE}/informacoes_estatisticas/indicadores_educacionais"
RENDA_PUBLICAS = f"{INDICADORES}/2023/nivel_socioeconomico/INSE_2023_escolas.xlsx"
# A última edição que mediu as particulares.
RENDA_PARTICULARES = f"{INDICADORES}/2015/nivel_socioeconomico/Indicador_Inse_2015.zip"
SAEB = f"{BASE}/ideb/resultados/divulgacao_ensino_medio_escolas_{ANOS[-1]}.zip"

BH = "3106200"
PROVAS = ("CN", "CH", "LC", "MT", "REDACAO")
PEDACO = 16_000_000
TAMANHO_MAXIMO = 100_000_000

ALUNOS = 20  # por ano; menos que isso, um aluno muda a média
PARTICIPACAO = 0.4  # do 3º ano; se só os melhores fazem a prova, a média engana
PROVAS_ACIMA = 8  # das dez: cinco por ano, dois anos


# Arquivos grandes -----------------------------------------------------------------------------


@dataclass
class Arquivo:
    nome: str
    metodo: int
    comprimido: int
    inicio: int


class ZipRemoto:
    """Um zip lido por pedaços: do pacote de 1 GB do Enem só interessa um arquivo."""

    def __init__(self, cliente: ClienteEducado, url: str):
        self.cliente, self.url = cliente, url
        fim = self._ler("bytes=-65557")  # o índice do zip fica no fim
        p = fim.rfind(b"PK\x05\x06")
        if p < 0:
            raise DadosMudaram(f"{url} não parece um zip")
        tamanho, comeco = struct.unpack("<II", fim[p + 12 : p + 20])
        indice = self._ler(f"bytes={comeco}-{comeco + tamanho - 1}")
        self.arquivos: list[Arquivo] = []
        i = 0
        while indice[i : i + 4] == b"PK\x01\x02":
            metodo = struct.unpack("<H", indice[i + 10 : i + 12])[0]
            comprimido = struct.unpack("<I", indice[i + 20 : i + 24])[0]
            n, extra, nota = struct.unpack("<HHH", indice[i + 28 : i + 34])
            onde = struct.unpack("<I", indice[i + 42 : i + 46])[0]
            nome = indice[i + 46 : i + 46 + n].decode("utf-8", "replace")
            self.arquivos.append(Arquivo(nome, metodo, comprimido, onde))
            i += 46 + n + extra + nota

    def _ler(self, faixa: str) -> bytes:
        return self.cliente.obter(self.url, {"Range": faixa}, maximo=PEDACO + 1)

    def linhas(self, final: str) -> Iterator[bytes]:
        """As linhas do único arquivo cujo nome termina assim."""
        achados = [a for a in self.arquivos if a.nome.lower().endswith(final.lower())]
        if len(achados) != 1:
            raise DadosMudaram(f"{final}: esperava um arquivo, achei {[a.nome for a in achados]}")
        a = achados[0]
        cabeca = self._ler(f"bytes={a.inicio}-{a.inicio + 29}")
        n, extra = struct.unpack("<HH", cabeca[26:30])
        p = a.inicio + 30 + n + extra
        fim = p + a.comprimido
        abrir = _abridor(a.metodo)
        resto = b""
        while p < fim:
            ate = min(p + PEDACO, fim)
            *inteiras, resto = (resto + abrir(self._ler(f"bytes={p}-{ate - 1}"))).split(b"\n")
            yield from inteiras
            p = ate
        if resto:
            yield resto


def _abridor(metodo: int) -> Callable[[bytes], bytes]:
    if metodo == 0:
        return lambda b: b
    if metodo == 8:
        return zlib.decompressobj(-15).decompress
    if metodo == 9:  # Deflate64: o Python não abre, e o Inep usa no arquivo de resultados
        return inflate64.Inflater().inflate
    raise DadosMudaram(f"compressão {metodo} desconhecida")


# Notas ------------------------------------------------------------------------------------------


@dataclass
class Notas:
    """As somas de uma escola num ano. Nenhuma linha de aluno fica guardada."""

    alunos: int = 0
    provas: list[float] = field(default_factory=lambda: [0.0] * 5)
    quadrados: float = 0.0
    media_somada: float = 0.0

    def juntar(self, notas: list[float]) -> None:
        media = sum(notas) / 5
        self.alunos += 1
        self.provas = [a + b for a, b in zip(self.provas, notas, strict=True)]
        self.media_somada += media
        self.quadrados += media * media

    def por_prova(self) -> list[float]:
        return [p / self.alunos for p in self.provas]


def somar_notas(linhas: Iterable[bytes]) -> dict[int, Notas]:
    """As notas de quem estuda em BH e fez as cinco provas, somadas por escola."""
    linhas = iter(linhas)
    colunas = {c: i for i, c in enumerate(next(linhas).decode("latin-1").strip().split(";"))}
    try:
        cidade, escola = colunas["CO_MUNICIPIO_ESC"], colunas["CO_ESCOLA"]
        notas = [colunas[f"NU_NOTA_{p}"] for p in PROVAS]
        presencas = [colunas[f"TP_PRESENCA_{p}"] for p in PROVAS[:4]]
    except KeyError as e:
        raise DadosMudaram(f"o Enem não tem mais a coluna {e}") from e
    procurado = f";{BH};".encode()
    saida: dict[int, Notas] = {}
    for linha in linhas:
        if procurado not in linha:
            continue
        r = linha.decode("latin-1").rstrip("\r").split(";")
        if r[cidade] != BH or not r[escola] or any(r[i] != "1" for i in presencas):
            continue
        if all(valores := [r[i] for i in notas]):
            saida.setdefault(int(r[escola]), Notas()).juntar([float(v) for v in valores])
    if not saida:
        raise DadosMudaram("nenhuma escola de BH nas notas do Enem")
    return saida


# As outras bases --------------------------------------------------------------------------------


def matriculas(linhas: Iterable[bytes]) -> dict[int, dict[str, Any]]:
    """Nome, rede e alunos do 3º ano de cada escola de BH, do Censo Escolar."""

    def abrir(linha: bytes) -> list[str]:
        return [c.strip('"') for c in linha.decode("latin-1").strip().split(";")]

    linhas = iter(linhas)
    c = {n: i for i, n in enumerate(abrir(next(linhas)))}
    saida = {}
    for linha in linhas:
        if BH.encode() not in linha:
            continue
        r = abrir(linha)
        if r[c["CO_MUNICIPIO"]] == BH:
            saida[int(r[c["CO_ENTIDADE"]])] = {
                "nome": r[c["NO_ENTIDADE"]],
                "rede": r[c["TP_DEPENDENCIA"]],
                "terceiro": int(float(r[c["QT_MAT_MED_3"]] or 0)),
            }
    return saida


def planilha(conteudo: bytes, escola: str, valor: str) -> dict[int, Any]:
    """Escola → valor, das linhas de BH de uma planilha do Inep (solta ou dentro de um zip)."""
    pacote = zipfile.ZipFile(io.BytesIO(conteudo))
    if soltas := [n for n in pacote.namelist() if n.endswith(".xlsx")]:
        conteudo = pacote.read(soltas[0])
    livro = openpyxl.load_workbook(io.BytesIO(conteudo), read_only=True)
    colunas: dict[str, int] = {}
    saida = {}
    for linha in livro.worksheets[0].iter_rows(values_only=True):
        if not colunas:
            if escola in linha:
                colunas = {str(n): i for i, n in enumerate(linha) if n}
                if valor not in colunas:
                    raise DadosMudaram(f"a planilha não tem a coluna {valor}")
        elif str(linha[colunas["CO_MUNICIPIO"]]) == BH:
            saida[int(linha[colunas[escola]])] = linha[colunas[valor]]
    if not saida:
        raise DadosMudaram(f"nenhuma escola de BH na planilha com {valor}")
    return saida


def numeros(valores: dict[int, Any]) -> dict[int, float]:
    """Só os números: "ND" e "-" são escolas sem nota divulgada."""
    return {e: float(v) for e, v in valores.items() if isinstance(v, int | float)}


# A conta ----------------------------------------------------------------------------------------


def reta(x: list[float], y: list[float]) -> Callable[[float], float]:
    inclinacao, base = statistics.linear_regression(x, y)
    return lambda v: base + inclinacao * v


def grupo(nome: str, rede: str) -> str:
    """Federais e militares têm regra própria de entrada e não puxam a reta das estaduais."""
    if rede == "1" or re.search(r"\bTIRADENTES\b|\bMILITAR\b", nome):
        return "especial"
    return "particular" if rede == "4" else "publica"


def comparar(escolas: list[dict[str, Any]]) -> dict[str, Any]:
    """Põe em cada escola a nota esperada para a renda e diz quais surpreendem."""
    x = [e["renda"] for e in escolas]
    esperada = reta(x, [e["nota"] for e in escolas])
    por_prova = [
        [reta(x, [e["anos"][a][p] for e in escolas]) for p in range(5)] for a in range(len(ANOS))
    ]
    no_ano = [reta(x, [statistics.fmean(e["anos"][a]) for e in escolas]) for a in range(len(ANOS))]
    com_saeb = [e for e in escolas if e["saeb"] is not None]
    no_saeb = (
        reta([e["renda"] for e in com_saeb], [e["saeb"] for e in com_saeb])
        if len(com_saeb) > len(escolas) / 2
        else None
    )
    for e in escolas:
        r = e["renda"]
        e["esperado"] = esperada(r)
        e["provas"] = sum(
            e["anos"][a][p] > por_prova[a][p](r) for a in range(len(ANOS)) for p in range(5)
        )
    desvio = statistics.pstdev(e["nota"] - e["esperado"] for e in escolas)
    for e in escolas:
        passou = e["nota"] - e["esperado"]
        e["surpreende"] = (
            passou > max(desvio, e["margem"])
            and e["provas"] >= PROVAS_ACIMA
            and all(
                statistics.fmean(e["anos"][a]) > no_ano[a](e["renda"]) for a in range(len(ANOS))
            )
            and (no_saeb is None or (e["saeb"] is not None and e["saeb"] > no_saeb(e["renda"])))
        )
    pontas = [min(x), max(x)]
    return {
        "escolas": len(escolas),
        "reta": [[v, round(esperada(v), 1)] for v in pontas],
        "desvio": round(desvio, 1),
        # Quanto da diferença de nota acompanha a renda, de 0 a 1.
        "renda_explica": round(statistics.correlation(x, [e["nota"] for e in escolas]) ** 2, 2),
    }


def montar(
    enem: list[dict[int, Notas]],
    censo: dict[int, dict[str, Any]],
    renda: dict[str, dict[int, float]],
    saeb: dict[int, float],
) -> dict[str, Any]:
    escolas, fora = [], {"poucos_alunos": 0, "poucos_na_prova": 0, "particular_sem_renda": 0}
    for codigo in sorted(set(enem[0]) | set(enem[-1])):
        cadastro = censo.get(codigo)
        if not cadastro or not cadastro["terceiro"]:
            continue  # código escondido pelo Inep, ou escola só de jovens e adultos
        notas = [ano.get(codigo, Notas()) for ano in enem]
        if min(n.alunos for n in notas) < ALUNOS:
            fora["poucos_alunos"] += 1
            continue
        participacao = notas[-1].alunos / cadastro["terceiro"]
        if participacao < PARTICIPACAO:
            fora["poucos_na_prova"] += 1
            continue
        qual = grupo(cadastro["nome"], cadastro["rede"])
        valor = renda["particular" if qual == "particular" else "publica"].get(codigo)
        if valor is None:
            fora["particular_sem_renda"] += qual == "particular"
            continue
        alunos = sum(n.alunos for n in notas)
        nota = sum(n.media_somada for n in notas) / alunos
        variancia = max(0.0, sum(n.quadrados for n in notas) / alunos - nota * nota)
        escolas.append(
            {
                "id": codigo,
                "nome": nome_da_escola(cadastro["nome"]),
                "grupo": qual,
                "renda": valor,
                "nota": nota,
                "margem": 2 * math.sqrt(variancia / alunos),
                "alunos": alunos,
                "participacao": min(1.0, participacao),
                "anos": [n.por_prova() for n in notas],
                "saeb": saeb.get(codigo),
            }
        )
    grupos = {
        g: comparar([e for e in escolas if e["grupo"] == g]) for g in ("publica", "particular")
    }
    return {"fora": fora, "grupos": grupos, "escolas": [para_o_site(e) for e in escolas]}


def para_o_site(e: dict[str, Any]) -> dict[str, Any]:
    saida = {
        "id": e["id"],
        "nome": e["nome"],
        "grupo": e["grupo"],
        "renda": round(e["renda"], 2),
        "nota": round(e["nota"]),
        "alunos": e["alunos"],
        "participacao": round(e["participacao"], 2),
    }
    if "esperado" in e:
        saida |= {
            "diferenca": round(e["nota"] - e["esperado"]),
            "margem": round(e["margem"]),
            "surpreende": e["surpreende"],
        }
    return saida


# Nomes ------------------------------------------------------------------------------------------

ACENTOS = {
    "alipio": "Alípio",
    "alvaro": "Álvaro",
    "amelia": "Amélia",
    "antonio": "Antônio",
    "araujo": "Araújo",
    "balao": "Balão",
    "bolivar": "Bolívar",
    "brandao": "Brandão",
    "cassia": "Cássia",
    "cecilia": "Cecília",
    "claudio": "Cláudio",
    "colegio": "Colégio",
    "coracao": "Coração",
    "decisao": "Decisão",
    "doroteia": "Doroteia",
    "educacao": "Educação",
    "elpidio": "Elpídio",
    "emilia": "Emília",
    "eucaristico": "Eucarístico",
    "escolapio": "Escolápio",
    "familia": "Família",
    "flavio": "Flávio",
    "franca": "França",
    "funcionarios": "Funcionários",
    "getulio": "Getúlio",
    "gracas": "Graças",
    "guimaraes": "Guimarães",
    "ines": "Inês",
    "joao": "João",
    "jose": "José",
    "logosofico": "Logosófico",
    "mauricio": "Maurício",
    "medio": "Médio",
    "missao": "Missão",
    "onesimo": "Onésimo",
    "olegario": "Olegário",
    "pompeia": "Pompeia",
    "providencia": "Providência",
    "sao": "São",
    "silverio": "Silvério",
    "simao": "Simão",
    "suica": "Suíça",
    "tres": "Três",
    "tecnica": "Técnica",
    "tecnico": "Técnico",
    "tecnologica": "Tecnológica",
    "tomas": "Tomás",
    "valladao": "Valladão",
    "vitorias": "Vitórias",
}
SIGLAS = {"XII", "II", "I", "BH", "PMMG", "SESI", "SEB", "M2", "UFMG"}
MIUDAS = {"da", "de", "do", "das", "dos", "e"}
# Os que o cadastro escreve de um jeito que ninguém usa.
APELIDOS = {
    "CENTRO FEDERAL DE EDUCACAO TECNOLOGICA DE MINAS GERAIS": "Cefet-MG",
    "UFMG - COLEGIO TECNICO": "Coltec, da UFMG",
    "SIC - ESCOLA PROFISSIONALIZANTE SANTO AGOSTINHO": "Escola Profissionalizante Santo Agostinho",
    "COLEGIO TIRADENTES DA PMMG UNIDADE NOSSA SRA DAS VITORIAS": (
        "Colégio Tiradentes, Nossa Senhora das Vitórias"
    ),
    "COLEGIO TIRADENTES PMMG - UNIDADE ARGENTINO MADEIRA": "Colégio Tiradentes, Argentino Madeira",
    "COLEGIO TIRADENTES PMMG GAMELEIRA": "Colégio Tiradentes, Gameleira",
    "COLEGIO TIRADENTES PMMG MINAS CAIXA": "Colégio Tiradentes, Minas Caixa",
    "COLEGUIUM - UNIDADE GUTIERREZ ENSINO FUNDAMENTAL E MEDIO": "Coleguium, Gutierrez",
    "CENTRO INTERESCOLAR DE CULTURA ARTE LINGUAGENS E TECNOLOGIAS": (
        "Centro Interescolar de Cultura, Arte, Linguagens e Tecnologias"
    ),
    "EE CAMINHO A LUZ": "E.E. Caminho à Luz",
}


def nome_da_escola(texto: str) -> str:
    texto = " ".join(texto.split())
    if texto in APELIDOS:
        return APELIDOS[texto]
    texto = re.sub(r"^COL ", "COLEGIO ", texto).replace(" STA ", " SANTA ")
    texto = re.sub(r"\s+-\s+(UNIDADE\s+(?=\D))?", ", ", texto)

    def palavra(m: re.Match) -> str:
        p = m.group()
        if p in SIGLAS:
            return p
        if p.lower() in MIUDAS:
            return p.lower()
        return ACENTOS.get(p.lower(), p.capitalize())

    texto = re.sub(r"\w+", palavra, texto)
    return re.sub(r"^Ee ", "E.E. ", texto)


def main() -> None:
    def notas_do_ano(ano: int) -> dict[int, Notas]:
        # Um cliente por linha de execução: a pausa entre pedidos vale para cada um.
        pacote = ZipRemoto(ClienteEducado(), ENEM.format(ano))
        return somar_notas(pacote.linhas(f"RESULTADOS_{ano}.csv"))

    cliente = ClienteEducado()
    with ThreadPoolExecutor(len(ANOS)) as executor:
        enem_ = executor.map(notas_do_ano, ANOS)
        censo = matriculas(ZipRemoto(cliente, CENSO).linhas(f"Tabela_Matricula_{ANOS[-1]}_V2.csv"))

        def baixar(url: str, escola: str, valor: str) -> dict[int, float]:
            return numeros(planilha(cliente.obter(url, maximo=TAMANHO_MAXIMO), escola, valor))

        renda = {
            "publica": baixar(RENDA_PUBLICAS, "ID_ESCOLA", "MEDIA_INSE"),
            "particular": baixar(RENDA_PARTICULARES, "CO_ESCOLA", "INSE_VALOR_ABSOLUTO"),
        }
        saeb = baixar(SAEB, "ID_ESCOLA", f"VL_NOTA_MEDIA_{ANOS[-1]}")
        enem = list(enem_)
    dados = {
        "url": "https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/enem",
        "extraido_em": datetime.now(BRASILIA).date().isoformat(),
        "anos": ANOS,
        **montar(enem, censo, renda, saeb),
    }
    texto = json.dumps(dados, ensure_ascii=False, separators=(",", ":"))
    SAIDA.write_text(texto + "\n", "utf-8", newline="\n")
    print(dados["grupos"], dados["fora"], f"{SAIDA.stat().st_size // 1024} KB")
    for e in sorted(dados["escolas"], key=lambda e: -e.get("diferenca", 0)):
        if e.get("surpreende"):
            print(e)


if __name__ == "__main__":
    main()
