"""A programação do mês dos centros culturais da Prefeitura, uma atividade de cada vez.

No Portal Belo Horizonte, cada centro publica o mês inteiro numa página só, e a agenda
(`agenda_bh`) conta a página como um evento. São eles que mais levam cultura para Barreiro, Venda
Nova, Norte e Nordeste: aqui, cada atividade com dia marcado vira um evento. As que se repetem
toda semana, quase sempre aulas, continuam só na página do mês.
"""

import re
from collections.abc import Iterator
from datetime import date, datetime
from urllib.parse import urlencode

from selectolax.lexbor import LexborHTMLParser as HTMLParser

from connectors.agenda_bh import (
    _MESES,
    BRASILIA,
    JANELA,
    PORTAL,
    AgendaMudou,
    entrada_gratuita,
    ler_pagina,
    ultima_pagina,
)
from connectors.base import Item, RawItem
from connectors.feeds import LIMITE_LINHA_FINA, texto_limpo
from connectors.http import ClienteEducado

MAXIMO_DE_PAGINAS = 5
MAXIMO_DE_CENTROS = 30

_PROGRAMACAO = re.compile(rf"\bprogramação\b.*?\b({'|'.join(_MESES)})\b", re.I)
_CENTRO = re.compile(r"\bCentro (?:Cultural|de Referência)\b.*", re.I)
_SEMANA = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")
_DIA_DA_SEMANA = re.compile("|".join(_SEMANA), re.I)
# "Dia 5, sábado, às 9h30" · "Dias 3, 10 e 17, quintas, das 18h às 19h30"
_DIAS = re.compile(r"^dias?\s+((?:\d{1,2}[º°]?(?:\s*,\s*|\s+e\s+)?)+)(.*)$", re.I)
# "De 8 a 12/12, terça a sábado, das 19h às 22h"
_DE_ATE = re.compile(r"^de\s+(\d{1,2})[º°]?(?:/\d{1,2})?\s+a\s+(\d{1,2})(?:/\d{1,2})?\b(.*)$", re.I)
_HORA = re.compile(r"\b(\d{1,2})h(\d{2})?")
_DETALHES = re.compile(
    r"^(?:classificação indicativa|público|inscrições|informações|visitação)", re.I
)
# Recados internos que escapam para a página: "(omitível: sinopse)", "– FALTA SINOPSE".
_RECADO = re.compile(r"\s*\((?:omit[ií]vel|somente)[^)]*\)", re.I)
_PENDENCIA = re.compile(r"\s*[-–—]?\s*\b(?:FALTA|REVER|VERIFICAR|CONFERIR)\b[^a-z]*$")
_EMAIL = re.compile(r"\S+@\S+\.\w+")
_FECHADA = re.compile(r"encaminhamento|atividade fechada|grupo fechado|exclusiv[oa] para", re.I)
_OFICINA = re.compile(r"\b(?:oficinas?|aulas?|cursos?|professora?|laboratório)\b", re.I)
_PALCO = re.compile(r"\b(?:peça|espetáculos?|shows?|apresentaç(?:ão|ões)|banda)\b", re.I)
# Seção da página → formato, nas palavras da agenda da Prefeitura.
_SECOES = {
    "artes cênicas": "espetaculo",
    "música": "show",
    "artes visuais": "exposicao",
    "audiovisual": "cinema",
    "cinema": "cinema",
    "literatura": "leitura",
    "destaque do mês": "evento-de-rua",
    "destaques do mês": "evento-de-rua",
}


class ConectorCentrosCulturais:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: interessa o mês que está no ar.
        hoje = datetime.now(BRASILIA).date()
        raws = []
        paginas = self._programacoes(hoje)
        for url, evento in list(paginas.items())[:MAXIMO_DE_CENTROS]:
            html = HTMLParser(self._cliente.obter(url).decode("utf-8", "replace"))
            gratis = entrada_gratuita(html)
            for a in ler_programacao(html, evento["titulo"], date.fromisoformat(evento["fim"])):
                local = "\n".join(filter(None, (nome_do_centro(evento["titulo"]), evento["local"])))
                raws.append(
                    RawItem(
                        source_id=self.name,
                        url=f"{url}#{a['inicio']}-{_ancora(a['titulo'])}",
                        payload={**a, "local": local, "gratis": gratis, "tipo": ""},
                    )
                )
        # Na virada do mês não há página nenhuma; página sem atividade é que é sinal de mudança.
        if paginas and not raws:
            raise AgendaMudou(f"Nenhuma atividade em {len(paginas)} programações")
        return list({r.url: r for r in raws}.values())

    def parse(self, raw: RawItem) -> list[Item]:
        return [
            Item(
                source_id=raw.source_id,
                tipo="evento",
                titulo=raw.payload["titulo"],
                linha_fina=raw.payload["descricao"],
                url=raw.url,
            )
        ]

    def _programacoes(self, hoje: date) -> dict[str, dict]:
        consulta = {
            "title": "Centro Cultural",
            "field_data_value": (hoje + JANELA).isoformat(),
            "field_data_end_value": hoje.isoformat(),
        }
        achadas: dict[str, dict] = {}
        for pagina in range(MAXIMO_DE_PAGINAS):
            url = f"{PORTAL}/eventos?{urlencode({**consulta, 'page': pagina})}"
            html = HTMLParser(self._cliente.obter(url).decode("utf-8", "replace"))
            achadas |= {u: e for u, e in ler_pagina(html, hoje) if _PROGRAMACAO.search(e["titulo"])}
            if pagina >= ultima_pagina(html):
                break
        return achadas


def nome_do_centro(titulo: str) -> str:
    achado = _CENTRO.search(titulo)
    return achado[0].strip() if achado else ""


def _ancora(titulo: str) -> str:
    return re.sub(r"\W+", "-", titulo.lower()).strip("-")[:60]


def ler_programacao(html: HTMLParser, titulo: str, fim: date) -> Iterator[dict]:
    """As atividades com dia marcado. O mês vem do título; o ano, do fim do período na agenda
    (o título às vezes traz o do ano passado)."""
    corpo = html.css_first(".listing-description .field--name-body")
    mes = _PROGRAMACAO.search(titulo)
    if corpo is None or not mes:
        return
    numero = _MESES.index(mes[1].lower()) + 1
    ano = fim.year - (numero > fim.month)
    secao, nome, texto = "", "", []
    for bloco in corpo.iter():
        linhas = _linhas(bloco)
        if bloco.tag == "h2":
            secao, nome, texto = " ".join(linhas).lower(), "", []
        elif bloco.tag == "h3" or _e_titulo(bloco, linhas):
            nome, texto = " ".join(linhas), []
        elif not any(_DETALHES.match(x) or [*_datas(x, ano, numero)] for x in linhas):
            texto += linhas
        elif nome and not _FECHADA.search(" ".join(linhas)):
            for linha in linhas:
                for inicio, ultimo, hora in _datas(linha, ano, numero):
                    limpo, resumo = _limpar(nome), _resumo(texto)
                    yield {
                        "titulo": limpo,
                        "descricao": resumo,
                        "inicio": inicio.isoformat(),
                        "fim": ultimo.isoformat(),
                        "hora": hora,
                        "formato": _formato(secao, limpo, resumo or ""),
                    }


def _linhas(bloco) -> list[str]:
    partes = re.split(r"<br\s*/?>|</li>", bloco.html or "")
    return [t for p in partes if (t := texto_limpo(p))]


def _e_titulo(bloco, linhas: list[str]) -> bool:
    """Um parágrafo todo em negrito, sem os dois-pontos de "Público:"."""
    if bloco.tag != "p" or len(linhas) != 1 or _DETALHES.match(linhas[0]):
        return False
    negrito = " ".join(texto_limpo(n.html) or "" for n in bloco.css("strong, b"))
    return bool(negrito) and re.sub(r"\W", "", negrito) == re.sub(r"\W", "", linhas[0])


def _datas(linha: str, ano: int, mes: int) -> Iterator[tuple[date, date, str | None]]:
    """Primeiro dia, último dia e hora. Um dia da semana que não bate derruba a data: é a página
    do mês errado, ou erro de digitação."""
    for trecho in linha.split(";"):
        trecho = trecho.strip()
        if achado := _DE_ATE.match(trecho):
            dias = [(int(achado[1]), int(achado[2]))]
            resto = achado[3]
        elif achado := _DIAS.match(trecho):
            dias = [(int(d), int(d)) for d in re.findall(r"\d+", achado[1])]
            resto = achado[2]
        else:
            continue
        hora, escrito = _HORA.search(resto), _DIA_DA_SEMANA.search(resto)
        for de, ate in dias:
            try:
                inicio, ultimo = date(ano, mes, de), date(ano, mes, ate)
            except ValueError:
                continue
            if ultimo < inicio or (escrito and escrito[0].lower() != _SEMANA[inicio.weekday()]):
                continue
            yield inicio, ultimo, f"{int(hora[1]):02}:{hora[2] or '00'}" if hora else None


def _limpar(nome: str) -> str:
    return _PENDENCIA.sub("", _RECADO.sub("", nome)).strip(" -–—.") or nome


def _resumo(texto: list[str]) -> str | None:
    junto = _EMAIL.sub("", _RECADO.sub("", " ".join(texto)))
    return None if "não se aplica" in junto.lower() else texto_limpo(junto, LIMITE_LINHA_FINA)


def _formato(secao: str, nome: str, resumo: str) -> str:
    # A peça que cita uma oficina no fim continua peça.
    if _OFICINA.search(nome) or (_OFICINA.search(resumo) and not _PALCO.search(resumo)):
        return "oficina"
    return _SECOES.get(secao, "oficina")
