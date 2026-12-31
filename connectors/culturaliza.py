"""Os rolês gratuitos do Culturaliza BH, um guia feito por gente que vai aos lugares.

O guia do fim de semana reúne uns 15 eventos num texto só, cada um com um serviço de três linhas:
"Quando", "Onde" e "Entrada". Daqui sai um evento de cada serviço, com o título que o guia deu e o
link para ele. O texto do guia não é guardado.
"""

import re
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from datetime import date, datetime
from email.utils import parsedate_to_datetime

from selectolax.lexbor import LexborHTMLParser as HTMLParser

from connectors.base import Item, RawItem
from connectors.datas import BRASILIA, dia_mais_perto, proximas_datas
from connectors.feeds import LIMITE_LINHA_FINA, texto_limpo
from connectors.http import ClienteEducado

FEED = "https://culturalizabh.com.br/index.php/category/gratuito-ou-a-baixo-custo/feed/"

_CONTEUDO = "{http://purl.org/rss/1.0/modules/content/}encoded"
_SERVICO = re.compile(
    r"^(Evento|Quando|Hora|Horário|Onde|Entrada|Ingressos|Quanto)\s*:\s*(.+)$", re.I | re.M
)
# Texto que junta vários eventos: o título dele não é o nome de nenhum.
_GUIA = re.compile(r"\brol[êe]s\b|\bo que (?:fazer|curtir)\b|\bguia\b|\bprogramação\b", re.I)
_DIA = re.compile(
    r"\b(domingo|segunda|terça|quarta|quinta|sexta|sábado)(?:-feira)?\s*\((\d{1,2})\)", re.I
)
# "de sexta (18) para sábado (19), a partir das 23h59": começa e acaba na mesma noite.
_VIRA_A_NOITE = re.compile(r"\s+para\s+\w+(?:-feira)?\s*\(\d{1,2}\)", re.I)
_HORA = re.compile(r"\b(\d{1,2})h(\d{2})?")
_LUGAR = re.compile(r"^(?:(?:debaixo|embaixo|em frente) (?:do|da|ao|à)\s+)?(.+?)\s*(?:\((.+?)\))?$")
_DE_GRACA = re.compile(r"gratuit|aberto ao público|evento de rua|franca", re.I)
_FORMATOS = (
    ("feira", r"\bfeiras?\b|\bliterário\b"),
    ("cinema", r"\bcine\b|\bcurtas?\b|\bfilmes?\b|\banimação\b|\bsessão da\b"),
    ("exposicao", r"\bexposição\b|\bmural\b"),
    ("espetaculo", r"\bpeça\b|\bespetáculo\b|\bteatro\b|\bcênicas\b|\bsessões\b"),
    ("oficina", r"\boficinas?\b|\bcursos?\b"),
    ("festa", r"\bfestas?\b|\bbailes?\b|\bparty\b|\bcultão\b|\bcelebra\b"),
    ("show", r"\bshows?\b|\bsamba\b|\bmcs\b|\brap\b|\bdjs?\b|\breggae\b|\bjazz\b|\bmúsica\b"),
)


class GuiaMudou(Exception):
    """O guia está no ar, mas nenhum evento dele deu para ler."""


class ConectorCulturaliza:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: o feed traz só as últimas dez publicações.
        publicacoes = ET.fromstring(self._cliente.obter(FEED)).findall(".//item")
        if not publicacoes:
            raise GuiaMudou("Feed sem publicações")
        raws, guias = {}, 0
        for item in publicacoes:
            titulo = texto_limpo(item.findtext("title")) or ""
            publicado = parsedate_to_datetime(item.findtext("pubDate")).astimezone(BRASILIA).date()
            link = (item.findtext("link") or "").split("?")[0]
            guias += "rolês gratuitos" in titulo.lower()
            for e in ler_publicacao(titulo, item.findtext(_CONTEUDO) or "", publicado):
                ancora = re.sub(r"\W+", "-", e["titulo"].lower()).strip("-")[:60]
                url = f"{link}#{e['inicio']}-{ancora}"
                raws[url] = RawItem(source_id=self.name, url=url, payload=e)
        if guias and not raws:
            raise GuiaMudou("Nenhum evento legível nos rolês gratuitos")
        return list(raws.values())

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


def ler_publicacao(titulo: str, corpo: str, publicado: date) -> Iterator[dict]:
    """Um evento por serviço. No guia, o nome é o subtítulo; na nota de um evento só, o título."""
    blocos = HTMLParser(corpo).css("h2, h3, p")
    servicos = [dict_do_servico(b.text()) for b in blocos]
    sozinho = sum(bool(s) for s in servicos) == 1 and not _GUIA.search(titulo)
    nome = next((s["evento"] for s in servicos if "evento" in s), titulo) if sozinho else None
    for bloco, servico in zip(blocos, servicos, strict=True):
        if bloco.tag != "p":
            if not sozinho:
                nome = texto_limpo(bloco.text()) if bloco.tag == "h3" else None
            continue
        datas = _datas(servico["quando"], publicado) if servico else None
        if not nome or not datas:
            continue
        entrada = next((servico[c] for c in ("entrada", "quanto", "ingressos") if c in servico), "")
        entrada = re.sub(r"^entrada:?\s+", "", entrada, flags=re.I)
        horario = servico.get("hora") or servico.get("horário") or servico["quando"]
        hora = _HORA.search(horario)
        yield {
            "titulo": nome,
            "descricao": texto_limpo(f"Entrada: {entrada}", LIMITE_LINHA_FINA) if entrada else None,
            "inicio": datas[0].isoformat(),
            "fim": datas[1].isoformat(),
            "hora": f"{int(hora[1]):02}:{hora[2] or '00'}" if hora else None,
            "local": _local(servico["onde"]),
            "formato": next((f for f, p in _FORMATOS if re.search(p, nome, re.I)), "evento-de-rua"),
            "tipo": "",
            "gratis": bool(_DE_GRACA.search(entrada)),
        }


def dict_do_servico(texto: str) -> dict[str, str]:
    """{"quando": …, "onde": …, "entrada": …}, ou vazio se o parágrafo não é um serviço."""
    linhas = re.sub(r"[ \t\xa0]+", " ", texto)
    servico = {nome.lower(): valor.strip() for nome, valor in _SERVICO.findall(linhas)}
    return servico if {"quando", "onde"} <= servico.keys() else {}


def _datas(quando: str, publicado: date) -> tuple[date, date] | None:
    """O guia diz "sexta (18)"; a nota de um evento só costuma dizer a data inteira."""
    dias = [
        dia_mais_perto(int(dia), None, semana, publicado)
        for semana, dia in _DIA.findall(_VIRA_A_NOITE.sub("", quando))
    ]
    if achados := sorted(d for d in dias if d and d >= publicado):
        return achados[0], achados[-1]
    por_extenso = proximas_datas(quando, publicado)
    if not por_extenso:
        return None
    # "até 3 de janeiro": já começou.
    return publicado if quando.lower().startswith("até") else por_extenso[0], por_extenso[1]


def _local(onde: str) -> str:
    """ "MIS BH (Av. Álvares Cabral, 560, Lourdes)" vira o nome numa linha e o endereço na outra."""
    nome, detalhe = _LUGAR.match(onde).groups()
    if not detalhe:
        return nome
    if not re.search(r"\d", detalhe):
        return f"{nome} - {detalhe}"
    rua, _, bairro = detalhe.rpartition(", ")
    com_bairro = rua and not re.search(r"\d", bairro)
    return f"{nome}\n{rua} - {bairro}" if com_bairro else f"{nome}\n{detalhe}"
