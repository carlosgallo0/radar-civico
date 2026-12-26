"""Câmara Municipal de BH: os vereadores em exercício, o partido, o bloco e quem lidera o quê.

Duas páginas abertas do portal: a lista dos vereadores (nome, partido, foto) e a de blocos e
bancadas. São agentes públicos (princípio 7): entram o nome parlamentar, o partido, a foto
oficial e os cargos; telefone e e-mail do gabinete ficam no site da Câmara.

Os projetos de cada vereador ficam na busca de proposições, que recusa robôs (ADR 0007 e 0015):
o Radar os acha pela autoria nas pautas das comissões e do plenário (`cmbh_comissoes`,
`cmbh_plenario`).

O robots.txt pede 10 s entre acessos: duas páginas, uns 20 s.
"""

import re
import unicodedata
from datetime import datetime
from urllib.parse import unquote

from selectolax.lexbor import LexborHTMLParser as HTMLParser

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado
from connectors.leis import BRASILIA, RespostaInesperada

PORTAL = "https://www.cmbh.mg.gov.br"
LISTA = f"{PORTAL}/vereadores"
BLOCOS = f"{PORTAL}/vereadores/bancadasblocos"
# A Câmara tem 41 cadeiras; menos que isso na lista é página pela metade.
CADEIRAS = 41


class ConectorCmbhVereadores:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: a lista é a de hoje, e o banco descarta o que não mudou.
        vereadores = ler_lista(self._pagina(LISTA))
        juntar_blocos(vereadores, ler_blocos(self._pagina(BLOCOS)))
        payload = {"lido_em": datetime.now(BRASILIA).date().isoformat(), "vereadores": vereadores}
        return [RawItem(source_id=self.name, url=LISTA, payload=payload)]

    def parse(self, raw: RawItem) -> list[Item]:
        return [
            Item(
                source_id=raw.source_id,
                tipo="indicador",
                titulo=f"Vereadores de BH ({len(raw.payload['vereadores'])})",
                url=raw.url,
            )
        ]

    def _pagina(self, url: str) -> str:
        return self._cliente.obter(url).decode("utf-8", "replace")


def chave(nome: str) -> str:
    """O nome sem acento, caixa nem pontuação: "Dra. Michelly Siqueira" → "dra michelly siqueira".

    As páginas da Câmara escrevem o endereço de cada vereador de vários jeitos (e com erros, como
    "bruno-petralva"); o nome parlamentar é o mesmo em todas.
    """
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", sem_acento.lower()).split())


def ler_lista(html: str) -> list[dict]:
    vereadores = []
    for bloco in HTMLParser(html).css("div.vereador"):
        link = bloco.css_first(".views-field-title a[href]")
        partido = bloco.css_first(".views-field-field-sigla .field-content")
        foto = bloco.css_first(".views-field-field-foto img[src]")
        if not link:
            continue
        nome = link.text(strip=True)
        vereadores.append(
            {
                "nome": nome,
                "url": PORTAL + unquote(link.attributes["href"]),
                "partido": partido.text(strip=True) if partido else None,
                "foto": foto.attributes["src"] if foto else None,
                "bloco": None,
                "liderancas": [],
            }
        )
    if len(vereadores) < CADEIRAS:
        raise RespostaInesperada(f"A lista de vereadores veio com {len(vereadores)} nomes")
    return sorted(vereadores, key=lambda v: chave(v["nome"]))


def ler_blocos(html: str) -> list[dict]:
    """Cada grupo da página ("Bloco BH Democrática", "Bancada PT"…) com os nomes e os cargos."""
    conteudo = HTMLParser(html).css_first(".view-liderancas .view-content")
    if not conteudo:
        raise RespostaInesperada("A página de blocos e bancadas mudou")
    grupos: list[dict] = []
    for no in conteudo.traverse():
        if no.tag == "h2":
            grupos.append({"nome": _limpo(no.text()), "membros": []})
        elif no.tag == "li" and grupos:
            link = no.css_first("a")
            if not link:
                continue
            cargo = re.search(r"\(([^)]+)\)", no.text())
            grupos[-1]["membros"].append(
                {"nome": _limpo(link.text()), "cargo": cargo[1].strip() if cargo else None}
            )
    if not any(g["nome"].startswith("Bloco") for g in grupos):
        raise RespostaInesperada("A página de blocos e bancadas veio sem blocos")
    return grupos


def juntar_blocos(vereadores: list[dict], grupos: list[dict]) -> None:
    """Põe em cada vereador o bloco e os cargos de liderança, com o nome do grupo junto."""
    por_nome = {chave(v["nome"]): v for v in vereadores}
    for grupo in grupos:
        for membro in grupo["membros"]:
            vereador = por_nome.get(chave(membro["nome"]))
            if not vereador:
                continue
            if grupo["nome"].startswith("Bloco "):
                vereador["bloco"] = grupo["nome"].removeprefix("Bloco ")
            vereador["liderancas"] += liderancas(membro["cargo"], grupo["nome"])


def liderancas(cargo: str | None, grupo: str) -> list[str]:
    """ "Vice-líder do Bloco e Líder de Governo", "Bloco BH Democrática" →
    ["Vice-líder do Bloco BH Democrática", "Líder de Governo"]."""
    if not cargo:
        return []
    cargos = []
    for parte in re.split(r"\s+e\s+", cargo):
        parte = re.sub(r"^vice-l[íi]der", "Vice-líder", parte.strip(), flags=re.IGNORECASE)
        parte = re.sub(r"\b(do Bloco|da Bancada)$", lambda m: f"{m[1][:2]} {grupo}", parte)
        cargos.append(parte)
    return cargos


def _limpo(texto: str) -> str:
    return " ".join(texto.replace("\xa0", " ").split())
