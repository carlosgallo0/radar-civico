"""Câmara Municipal de BH: projetos votados no plenário, pelo resultado de cada reunião.

A busca de proposições recusa robôs ("Pesquisa de fonte não autorizada") mesmo com o
formulário enviado como a página o envia; pela ADR 0015, recusa de fato continua recusada.
A busca de reuniões responde: cada reunião do plenário publica a pauta e o "Resultado da
reunião" (.docx), com cada projeto, a ementa, a autoria e o que aconteceu com ele.
A pauta sai na véspera, no mesmo formato: no dia da reunião, ela vale até o resultado sair, para
o site poder dizer quantas votações há hoje.
Ver docs/decisoes/0007-casas-legislativas.md e 0015-fontes-publicas-seguem-a-lai.md.

O robots.txt pede 10 s entre acessos: por isso, só as reuniões mais recentes.
"""

import io
import re
import zipfile
from collections.abc import Iterator
from datetime import date, datetime, timedelta
from html import unescape

from selectolax.lexbor import LexborHTMLParser as HTMLParser

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado
from connectors.leis import BRASILIA, RespostaInesperada, criar_item, montar_texto

PORTAL = "https://www.cmbh.mg.gov.br"
BUSCA = f"{PORTAL}/sites/all/modules/consulta_reunioes_v2"
PLENARIO = "12c907f780ee175d0010ee175f0500003"  # código do órgão promotor na busca
# A lista vem da mais nova para a mais antiga, 7 por página. As futuras ainda não têm resultado.
MAXIMO_DE_REUNIOES = 5
DIAS_PARA_TRAS = 10

_FORMULARIO = {
    "metodo": "", "paginaRequerida": "1", "urlReuniao": "", "mobile": "0", "idReuniao": "",
    "buscaViaUrl": "", "data": "", "orgaoPromotor": PLENARIO, "assunto": "[assunto]",
}  # fmt: skip

# Espécie no documento → sigla do Radar (connectors/leis.py).
SIGLAS = {
    "PROJETO DE LEI": "PL",
    "PROJETO DE LEI COMPLEMENTAR": "PLC",
    "PROPOSTA DE EMENDA À LEI ORGÂNICA": "PELO",
    "PROJETO DE RESOLUÇÃO": "PRE",
}
_CABECALHO = re.compile(
    r"^(?P<especie>[A-ZÁÉÍÓÚÂÊÔÃÕÇ ]+?) (?P<numero>\d+)/(?P<ano>\d{4})"
    r"(?: - (?P<turno>PRIMEIRO|SEGUNDO|[ÚU]NICO) TURNO| - TURNO [ÚU]NICO)?\s*$"
)
_RESULTADO = re.compile(
    r"^(Aprovad|Rejeitad|Transferid|Retirad|Adiad|Prejudicad|Interrompid|Mantid|Derrubad|"
    r"Sobrestad|Encerrad)",
    re.IGNORECASE,
)
_TURNOS = {"PRIMEIRO": "1º turno", "SEGUNDO": "2º turno"}
_TITULO_DA_REUNIAO = re.compile(r"(\d{2}/\d{2}/\d{4})")


class ConectorCmbhPlenario:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: o resultado de uma reunião pode sair dias depois dela, e o banco
        # descarta o que já tem.
        hoje = hoje_em_bh()
        desde = hoje - timedelta(days=DIAS_PARA_TRAS)
        reunioes = [
            (dia, caminho)
            for dia, caminho in ler_reunioes(self._consultar("pesquisar.php"))
            if desde <= dia <= hoje
        ][:MAXIMO_DE_REUNIOES]
        raws = []
        for dia, caminho in reunioes:
            detalhe = self._consultar("proxy.php", urlReuniao=caminho)
            documento = link_do_resultado(detalhe)
            if not documento and dia == hoje:  # o resultado sai no fim do dia, às vezes no seguinte
                documento = link_da_pauta(detalhe)
            if documento:
                docx = self._cliente.obter(documento)
                raws += list(self._projetos(dia, caminho, docx))
        return raws

    def parse(self, raw: RawItem) -> list[Item]:
        return [criar_item(raw)]

    def _consultar(self, acao: str, **campos: str) -> str:
        resposta = self._cliente.consultar(f"{BUSCA}/{acao}", {**_FORMULARIO, **campos})
        return resposta.decode("utf-8", "replace")

    def _projetos(self, dia: date, caminho: str, docx: bytes) -> Iterator[RawItem]:
        id_reuniao = caminho.rsplit("=", 1)[-1]
        for projeto in ler_resultado(paragrafos_do_docx(docx)):
            payload = montar_texto(
                sigla=projeto["sigla"],
                numero=projeto["numero"],
                ano=projeto["ano"],
                ementa=projeto["ementa"],
                data=dia,
                autores=projeto["autores"],
            )
            payload["situacao"] = projeto["situacao"]
            chave = f"{projeto['sigla']}-{projeto['numero']}-{projeto['ano']}"
            yield RawItem(
                source_id=self.name,
                # A página da reunião, que qualquer pessoa abre; o parâmetro só separa os
                # projetos da mesma reunião.
                url=f"{PORTAL}/atividade-legislativa/pesquisar-reunioes/{id_reuniao}?proposicao={chave}",
                payload=payload,
            )


def hoje_em_bh() -> date:
    return datetime.now(BRASILIA).date()


def ler_reunioes(html: str) -> Iterator[tuple[date, str]]:
    """(dia, endereço do detalhe) de cada reunião da página de resultados."""
    pagina = HTMLParser(html)
    achou = False
    for titulo in pagina.css("span.detalhar_reunioes[data-caminho]"):
        achou = True
        if data := _TITULO_DA_REUNIAO.search(titulo.text()):
            yield datetime.strptime(data[1], "%d/%m/%Y").date(), titulo.attributes["data-caminho"]
    if not achou and "Resultados da pesquisa" not in html:
        raise RespostaInesperada("A busca de reuniões da Câmara de BH mudou")


def link_do_resultado(html: str) -> str | None:
    return _link_do_documento(html, "Resultado da reuni")


def link_da_pauta(html: str) -> str | None:
    return _link_do_documento(html, "Pauta d")  # "Pauta da reunião" ou "Pauta de reunião"


def _link_do_documento(html: str, comeco: str) -> str | None:
    for item in HTMLParser(html).css("li"):
        titulo = item.css_first("h4")
        link = item.css_first("a[href]")
        if titulo and link and titulo.text(strip=True).startswith(comeco):
            return link.attributes["href"]
    return None


def paragrafos_do_docx(docx: bytes) -> list[str]:
    xml = zipfile.ZipFile(io.BytesIO(docx)).read("word/document.xml").decode("utf-8")
    textos = (
        unescape("".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", p))).strip()
        for p in re.findall(r"<w:p[ >].*?</w:p>", xml, re.DOTALL)
    )
    return [t for t in textos if t]


def ler_resultado(paragrafos: list[str]) -> Iterator[dict]:
    """Cada projeto votado: cabeçalho, ementa, autoria e o último resultado do bloco.

    Requerimentos, recursos e moções ficam de fora: só entram as espécies de `SIGLAS`.
    """
    atual: dict | None = None
    for texto in paragrafos:
        if cabecalho := _CABECALHO.match(texto):
            if atual:
                yield _fechar(atual)
            sigla = SIGLAS.get(cabecalho["especie"].strip())
            atual = (
                {
                    "sigla": sigla,
                    "numero": cabecalho["numero"],
                    "ano": cabecalho["ano"],
                    "turno": _TURNOS.get(cabecalho["turno"] or ""),
                    "ementa": None,
                    "autores": [],
                    "resultado": None,
                }
                if sigla
                else None
            )
        elif atual is None:
            continue
        elif texto.startswith("EMENTA:"):
            atual["ementa"] = texto.removeprefix("EMENTA:").strip()
        elif texto.startswith("AUTORIA:"):
            atual["autores"] = autores(texto.removeprefix("AUTORIA:"))
        elif _RESULTADO.match(texto):
            atual["resultado"] = texto
    if atual:
        yield _fechar(atual)


def _fechar(projeto: dict) -> dict:
    return {**projeto, "situacao": situacao(projeto["resultado"], projeto["turno"])}


def situacao(resultado: str | None, turno: str | None) -> str:
    """ "Aprovado o substitutivo nº 1. Prejudicado o projeto", 2º turno → "Aprovado em 2º turno"."""
    em = f" em {turno}" if turno else ""
    if not resultado:
        return f"Na pauta do plenário{em}"
    if re.match(r"Aprovad", resultado, re.IGNORECASE):
        return f"Aprovado{em}"
    if re.match(r"Rejeitad", resultado, re.IGNORECASE):
        return f"Rejeitado{em}"
    if re.match(r"(Transferid|Adiad)", resultado, re.IGNORECASE):
        return f"Adiado{em}"
    if re.match(r"Retirad", resultado, re.IGNORECASE):
        return "Retirado de pauta"
    return resultado.rstrip(".")


def autores(autoria: str) -> list[dict]:
    """ "Ver.(a) Fulana; Beltrano" — o "Ver.(a)" vale para a lista toda."""
    vereadores = bool(re.match(r"\s*Ver\.\s*\(a\)", autoria))
    nomes = (re.sub(r"^\s*Ver\.\s*\(a\)\s*", "", n).strip(" .") for n in autoria.split(";"))
    lista = []
    for nome in nomes:
        if not nome:
            continue
        prefeitura = nome.startswith("Executivo")
        lista.append(
            {
                "nome": "Prefeitura" if prefeitura else nome,
                "partido": None,
                "parlamentar": vereadores and not prefeitura,
            }
        )
    return lista
