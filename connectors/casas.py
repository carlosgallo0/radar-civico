"""Casas de cultura que publicam a própria agenda numa página só.

Cada casa é uma fonte com o seu leitor; todas guardam os mesmos campos da agenda da Prefeitura,
para o site tratar tudo igual.
"""

import re
from collections.abc import Callable
from datetime import date, datetime
from urllib.parse import urljoin

from selectolax.lexbor import LexborHTMLParser as HTMLParser
from selectolax.lexbor import LexborNode as Node

from connectors.base import Item, RawItem
from connectors.datas import BRASILIA, dia_mais_perto, dias_da_semana
from connectors.eventos_licenciados import capitalizar
from connectors.feeds import LIMITE_LINHA_FINA, texto_limpo
from connectors.http import ClienteEducado
from connectors.imagens import Foto, foto_do_bloco

_DIA_POR_EXTENSO = re.compile(r"(\d{1,2}) (\w+), (\d{4})")
_MESES = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]  # fmt: skip


class AgendaMudou(Exception):
    """A página respondeu, mas sem eventos legíveis: provavelmente mudou de formato."""


class ConectorCasa:
    def __init__(
        self,
        name: str,
        cliente: ClienteEducado,
        pagina: str,
        local: str,
        ler: Callable[[HTMLParser], list[dict]],
        foto: str | None = None,
        detalhe: Callable[[HTMLParser], dict] | None = None,
        vazia: str | None = None,
    ):
        self.name = name
        self._cliente = cliente
        self._pagina = pagina
        self._local = local
        self._ler = ler
        # Onde está a foto na página do evento, quando a agenda não traz nenhuma.
        self._foto = foto
        # O que só a página do evento diz, como o horário e o preço.
        self._detalhe = detalhe
        # O que a casa escreve quando não tem nada marcado: aí a agenda vazia não é erro.
        self._vazia = vazia

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: interessa o que está na agenda agora.
        html = HTMLParser(self._cliente.obter(self._pagina).decode("utf-8", "replace"))
        eventos = self._ler(html)
        if not eventos and self._vazia and self._vazia in html.text():
            return []
        if not eventos:
            raise AgendaMudou(f"Nenhum evento em {self._pagina}")
        for e in eventos:
            e["link"] = urljoin(self._pagina, e["link"])
        if self._foto:
            fotos = {link: self._foto_da_pagina(link) for link in {e["link"] for e in eventos}}
            eventos = [{**e, **fotos[e["link"]]} for e in eventos]
        if self._detalhe:
            eventos = [{**e, **self._detalhes_da_pagina(e["link"])} for e in eventos]
        return [
            RawItem(
                source_id=self.name,
                # Um artista que volta outro dia tem o mesmo link: a data separa os dois.
                url=f"{e.pop('link')}#{e['inicio']}",
                payload={"fim": e["inicio"], **e, "local": self._local, "tipo": ""},
            )
            for e in eventos
        ]

    def _detalhes_da_pagina(self, link: str) -> dict:
        try:
            return self._detalhe(HTMLParser(self._cliente.obter(link).decode("utf-8", "replace")))
        except Exception as erro:  # o que a agenda diz já vale
            print(f"{self.name}: sem detalhes de {link} ({erro})")
            return {}

    def _foto_da_pagina(self, link: str) -> Foto:
        try:
            pagina = self._cliente.obter(link).decode("utf-8", "replace")
        except Exception as erro:  # sem foto o evento ainda vale
            print(f"{self.name}: sem foto de {link} ({erro})")
            return {}
        corpo = HTMLParser(pagina).body
        return foto_do_bloco(corpo, self._foto, link) if corpo else {}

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


def ler_clube_de_jazz(html: HTMLParser) -> list[dict]:
    eventos = []
    for show in html.css(".gig"):
        link, dia = show.css_first(".gig__nome a"), show.css_first("time[datetime]")
        categorias = (show.attributes.get("data-cats") or "").split()
        # "evento" é noite fechada, sem público.
        if link is None or dia is None or "evento" in categorias:
            continue
        detalhes = [_texto(show, ".gig__sub"), _texto(show, ".gig__tags")]
        eventos.append(
            {
                "titulo": texto_limpo(link.text()),
                "descricao": texto_limpo(" · ".join(filter(None, detalhes)), LIMITE_LINHA_FINA),
                "inicio": dia.attributes["datetime"][:10],
                "hora": _hora(_texto(show, ".gig__hora")),
                "formato": "curso" if "escola" in categorias else "show",
                "gratis": False,
                **foto_do_bloco(show, ".gig__foto img", "https://clubedejazzdocafe.com"),
                "link": link.attributes["href"],
            }
        )
    return eventos


def ler_cafe_com_letras(html: HTMLParser) -> list[dict]:
    eventos = []
    for linha in html.css("a[data-event-start]"):
        titulo = _texto(linha, ".ev-t")
        if not titulo:
            continue
        inicio = linha.attributes["data-event-start"]
        livro = linha.attributes.get("data-event-category") == "books"
        eventos.append(
            {
                "titulo": titulo,
                "descricao": _texto(linha, ".ev-complemento"),
                "inicio": inicio[:10],
                "hora": inicio[11:16] or None,
                "formato": "leitura" if livro else "show",
                "gratis": "gratuita" in (_texto(linha, ".couvert") or "").lower(),
                "link": linha.attributes["href"],
            }
        )
    return eventos


def ler_teatro_feluma(html: HTMLParser) -> list[dict]:
    eventos = []
    for bloco in html.css(".mec-event-article"):
        link, dia = bloco.css_first(".mec-event-title a"), _texto(bloco, ".mec-event-date")
        data = _DIA_POR_EXTENSO.match((dia or "").lower())
        if link is None or not data or data[2] not in _MESES:
            continue
        titulo = texto_limpo(link.text())
        eventos.append(
            {
                "titulo": titulo,
                "descricao": None,
                "inicio": f"{data[3]}-{_MESES.index(data[2]) + 1:02}-{int(data[1]):02}",
                "hora": _hora(_texto(bloco, ".mec-start-time")),
                # A casa não diz o tipo; o título costuma começar por ele.
                "formato": titulo.split()[0].lower().replace("á", "a"),
                "gratis": False,
                **foto_do_bloco(bloco, ".mec-event-img img", "https://teatrofeluma.org.br"),
                "link": link.attributes["href"],
            }
        )
    return eventos


_PERIODO = re.compile(r"(\d{2})/(\d{2})/(\d{2})(?:\s+a\s+(\d{2})/(\d{2})/(\d{2}))?")
# Mais longo que isso é acervo permanente, não programação.
MAIOR_TEMPORADA = 366  # dias
_GENEROS_DO_CCBB = {
    "exposição": "exposicao", "artes cênicas": "espetaculo", "teatro": "espetaculo",
    "dança": "espetaculo", "música": "show", "cinema": "cinema",
}  # fmt: skip


def ler_ccbb(html: HTMLParser) -> list[dict]:
    eventos = {}
    for link in html.css("a[href*='/belo-horizonte/programacao/']"):
        # O destaque e os cartões são montados de jeitos diferentes: vale o que cerca o link.
        bloco = link.parent
        while bloco is not None and bloco.css_first("h2, h4") is None:
            bloco = bloco.parent
        titulo = _texto(bloco, "h2, h4") if bloco is not None else None
        periodo = _PERIODO.search(bloco.text()) if titulo else None
        if not periodo or len(bloco.css("h2, h4")) > 1:
            continue
        dia, mes, ano, *ultimo = periodo.groups()
        inicio = date(2000 + int(ano), int(mes), int(dia))
        fim = date(2000 + int(ultimo[2]), int(ultimo[1]), int(ultimo[0])) if ultimo[0] else inicio
        if (fim - inicio).days > MAIOR_TEMPORADA:
            continue
        generos = ((texto_limpo(s.text()) or "").lower() for s in bloco.css("span"))
        formato = next((_GENEROS_DO_CCBB[g] for g in generos if g in _GENEROS_DO_CCBB), "oficina")
        eventos[link.attributes["href"]] = {
            "titulo": titulo,
            "descricao": None,
            "inicio": inicio.isoformat(),
            "fim": fim.isoformat(),
            "hora": None,
            "formato": formato,
            "gratis": False,
            "link": link.attributes["href"],
        }
    return list(eventos.values())


def ler_detalhe_do_ccbb(html: HTMLParser) -> dict:
    """O quadro com "Quinta a segunda, às 20h", a sala e o preço."""
    quadro = html.css_first(".ccbb-classificacao-container")
    linhas = [t for p in quadro.css("p") if (t := texto_limpo(p.text()))] if quadro else []
    quando = next((x for x in linhas if _HORA_NO_TEXTO.search(x)), None)
    if not quando:
        return {}
    return {
        "descricao": texto_limpo(" · ".join(linhas), LIMITE_LINHA_FINA),
        "hora": _hora(_HORA_NO_TEXTO.search(quando)[0]),
        "dias": dias_da_semana(quando),
        "gratis": any("entrada gratuita" in x.lower() for x in linhas),
    }


_DIA_DA_PAGINA = re.compile(r"(\d{1,2}) de (\w+) \((\w+)")
_ENTRE_ASPAS = re.compile(r"[“\"](.+?)[”\"]")
_FORMATOS_DO_ESPACO = (
    ("roda de conversa", "mesa-de-conversa"), ("conversa", "mesa-de-conversa"),
    ("mostra", "exposicao"), ("abertura", "exposicao"), ("exposição", "exposicao"),
)  # fmt: skip


def ler_espaco_do_conhecimento(html: HTMLParser) -> list[dict]:
    """O mês inteiro, dia por dia. São umas quatro sessões de planetário por dia: viram um evento
    só, com os horários na descrição, para não tomar a agenda."""
    eventos = []
    hoje = datetime.now(BRASILIA).date()
    for titulo_do_dia in html.css("h2.prog-day"):
        dia = _DIA_DA_PAGINA.match((texto_limpo(titulo_do_dia.text()) or "").lower())
        inicio = dia_mais_perto(int(dia[1]), dia[2], dia[3], hoje) if dia else None
        lista = titulo_do_dia.next
        while lista is not None and lista.tag != "div":
            lista = lista.next
        if inicio is None or lista is None:
            continue
        sessoes = []
        for bloco in lista.css(".prog-item"):
            link, titulo = bloco.css_first("a.prog-link"), _texto(bloco, "h1")
            if link is None or not titulo:
                continue
            hora = _hora(_texto(bloco, "time"))
            if "planetário" in titulo.lower():
                sessoes.append((hora, titulo))
                continue
            resumo = re.sub(r"^Descrição:\s*", "", _texto(bloco, ".desc") or "")
            comeco = titulo.lower()
            eventos.append(
                {
                    "titulo": titulo,
                    "descricao": texto_limpo(resumo.replace("[…]", "…"), LIMITE_LINHA_FINA),
                    "inicio": inicio.isoformat(),
                    "hora": hora,
                    "formato": next(
                        (f for nome, f in _FORMATOS_DO_ESPACO if comeco.startswith(nome)), "oficina"
                    ),
                    "gratis": False,
                    "link": link.attributes["href"],
                }
            )
        if sessoes:
            eventos.append(_planetario(inicio, sessoes))
    return eventos


def _planetario(inicio: date, sessoes: list[tuple[str | None, str]]) -> dict:
    filmes = []
    for hora, titulo in sessoes:
        nome = _ENTRE_ASPAS.search(titulo)
        comentada = " (comentada)" if "comentada" in titulo.lower() else ""
        quando = (hora or "").replace(":00", "h").replace(":", "h")
        filmes.append(f"{quando} {nome[1] if nome else titulo}{comentada}".strip())
    quantas = "1 sessão" if len(sessoes) == 1 else f"{len(sessoes)} sessões"
    return {
        "titulo": f"Planetário: {quantas}",
        "descricao": texto_limpo(" · ".join(filmes), LIMITE_LINHA_FINA),
        "inicio": inicio.isoformat(),
        "hora": min((hora for hora, _ in sessoes if hora), default=None),
        "formato": "sessao",
        "gratis": False,
        "link": "https://www.ufmg.br/espacodoconhecimento/planetario/programacao/",
    }


_DATA_DA_OBRA = re.compile(r"(\d{1,2}) de (\w+) \| (\w+)(?: \| (.+))?")
_HORA_E_NOME = re.compile(r"(?:(\d{1,2}[:h]\d{0,2})\s+)?(.+)")


def ler_a_obra(html: HTMLParser) -> list[dict]:
    """ "08 de Janeiro | Sexta | R$ 30" e "22:00 SHOW CHURRUS + FESTA PARADISE"."""
    hoje = datetime.now(BRASILIA).date()
    eventos = {}
    for bloco in html.css(".box"):  # a página repete os primeiros em outra faixa
        quando = _DATA_DA_OBRA.match(_texto(bloco, ".data") or "")
        inicio = dia_mais_perto(int(quando[1]), quando[2], quando[3], hoje) if quando else None
        titulo = _texto(bloco, "h2")
        if not inicio or not titulo:
            continue
        hora, nome = _HORA_E_NOME.match(titulo).groups()
        preco = quando[4]
        detalhes = [t for p in bloco.css("p, td") if (t := texto_limpo(p.text()))]
        detalhes = [d for d in detalhes if not re.search(r"ingresso|promo", d, re.I)]
        eventos[inicio, nome] = {
            "titulo": capitalizar(nome) if nome.isupper() else nome,
            "descricao": texto_limpo(" · ".join([*detalhes, preco or ""]), LIMITE_LINHA_FINA),
            "inicio": inicio.isoformat(),
            "hora": _hora(hora),
            "formato": "show" if nome.lower().startswith("show") else "festa",
            "gratis": bool(re.search(r"gr[áa]tis|gratuit|free|franca", preco or "", re.I)),
            "link": "/",
        }
    return list(eventos.values())


_HORA_NO_TEXTO = re.compile(r"\d{1,2}(?:h|:\d{2})(?:\d{2})?")


def _texto(bloco: Node, seletor: str) -> str | None:
    achado = bloco.css_first(seletor)
    return texto_limpo(achado.text()) if achado else None


def _hora(texto: str | None) -> str | None:
    """A hora de começar: de "13h30 às 17h30" sai "13:30"."""
    achado = re.match(r"(\d{1,2})(?:h|:)(\d{2})?", texto or "")
    return f"{int(achado[1]):02}:{achado[2] or '00'}" if achado else None


CASAS = {
    "clube_de_jazz": {
        "pagina": "https://clubedejazzdocafe.com/agenda/",
        "local": "Clube de Jazz do Café com Letras",
        "ler": ler_clube_de_jazz,
    },
    "cafe_com_letras": {
        "pagina": "https://www.cafecomletras.com.br/programacao",
        "local": "Café com Letras",
        "ler": ler_cafe_com_letras,
        "foto": "figure.foto img[src^='/img/destaques/']",
    },
    "teatro_feluma": {
        "pagina": "https://teatrofeluma.org.br/",
        "local": "Teatro Feluma",
        "ler": ler_teatro_feluma,
        # Em recesso, o calendário do site (Modern Events Calendar) mostra só este aviso.
        "vazia": "Nenhum evento encontrado",
    },
    "ccbb_bh": {
        "pagina": "https://ccbb.com.br/belo-horizonte/programacao/",
        "local": "Centro Cultural Banco do Brasil - CCBB\nPraça da Liberdade, 450 - Funcionários",
        "ler": ler_ccbb,
        "detalhe": ler_detalhe_do_ccbb,
    },
    "espaco_do_conhecimento": {
        "pagina": "https://www.ufmg.br/espacodoconhecimento/programacao/",
        "local": "Espaço do Conhecimento UFMG\nPraça da Liberdade, 700 - Funcionários",
        "ler": ler_espaco_do_conhecimento,
    },
    "a_obra": {
        "pagina": "https://www.aobra.com.br/",
        "local": "A Obra\nRua Rio Grande do Norte, 1168 - Funcionários",
        "ler": ler_a_obra,
    },
}
