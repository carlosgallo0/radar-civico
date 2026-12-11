"""Câmara Municipal de BH: leis, emendas à Lei Orgânica e decretos, pela busca do site.

Os projetos ficam de fora: a busca de proposições só aceita pedidos feitos pela própria página
("Pesquisa de fonte não autorizada"), e os termos de uso proíbem contornar isso.
Ver docs/decisoes/0007-casas-legislativas.md.

O robots.txt pede 10 s entre acessos, e cada lei tem uma página: por isso, poucas por vez.
"""

import re
from collections.abc import Iterator
from datetime import date, datetime
from itertools import islice

from selectolax.lexbor import LexborHTMLParser as HTMLParser
from selectolax.lexbor import LexborNode as Node

from connectors.base import Item, RawItem
from connectors.feeds import texto_limpo
from connectors.http import ClienteEducado
from connectors.leis import RespostaInesperada, criar_item, montar_texto

PORTAL = "https://www.cmbh.mg.gov.br"
BUSCA = f"{PORTAL}/sites/all/modules/consulta_normas"

# sigla → (código do tipo no site, quantas páginas de 7, quantas normas abrir). Juntas, cabem no
# limite de tempo da coleta; o banco guarda as mais antigas.
NORMAS = {
    "LEI": ("2c907f78064b443701064b444c020008", 2, 14),
    "ELO": ("2c907f78064b443701064b444bb80006", 1, 2),
    "DEC": ("2c907f7809dba21a0109df3553190007", 1, 4),
}
# Decretos que só mexem no orçamento ou nos cargos são a maioria: nem vale abrir a página deles.
_SEM_INTERESSE = re.compile(r"^Abre créditos? |cargos de provimento em comissão", re.IGNORECASE)
# O formulário vai como o site o envia, com o nome do campo no lugar do que ficou vazio.
_FORMULARIO = {
    "metodo": "", "paginaRequerida": "1", "urlNorma": "", "idNorma": "", "buscarEmendas": "",
    "buscaViaUrl": "", "mobile": "0", "tipoDeNorma": "", "numero": "[número]", "ano": "[ano]",
    "assunto": "[assunto]", "assunto2": "[assunto2]", "autoria": "[autoria]", "tema": "",
}  # fmt: skip


class ConectorCmbh:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: a lista não diz a data, e o banco descarta o que já tem.
        return [
            raw
            for sigla, (_, _, quantas) in NORMAS.items()
            for raw in islice(self._normas(sigla), quantas)
        ]

    def parse(self, raw: RawItem) -> list[Item]:
        return [criar_item(raw)]

    def _normas(self, sigla: str) -> Iterator[RawItem]:
        tipo, paginas, _ = NORMAS[sigla]
        for pagina in range(1, paginas + 1):
            lista = self._consultar("pesquisar.php", tipoDeNorma=tipo, paginaRequerida=str(pagina))
            normas = lista.css("ul.lista-pesquisas li")
            if not normas and pagina == 1:
                raise RespostaInesperada(f"Nenhum resultado na busca por {sigla}")
            for norma in normas:
                titulo = norma.css_first("[data-caminho]")
                ementa = _depois_do_rotulo(norma.html, "Ementa")
                if not titulo or not ementa:
                    raise RespostaInesperada(f"Norma ilegível na busca por {sigla}")
                if sigla != "DEC" or not _SEM_INTERESSE.search(ementa):
                    yield self._norma(sigla, titulo, ementa)

    def _norma(self, sigla: str, titulo: Node, ementa: str) -> RawItem:
        numero, ano = re.search(r"(\d+)/(\d{4})", titulo.text()).groups()
        pagina = self._consultar("proxy.php", urlNorma=titulo.attributes["data-caminho"])
        endereco = pagina.css_first("#novaUrl")
        publicacao = _depois_do_rotulo(pagina.html, "Data d[ea] publicação")
        if not endereco or not publicacao:
            raise RespostaInesperada(f"Página ilegível: {sigla} {numero}/{ano}")
        dados = montar_texto(
            sigla=sigla,
            numero=numero,
            ano=ano,
            ementa=ementa,
            data=_dia(publicacao),
            autores=_autores(_depois_do_rotulo(pagina.html, "Autoria")),
        )
        # Serve para descobrir o tema; o site não mostra. Entre colchetes vêm nomes próprios.
        palavras = _depois_do_rotulo(pagina.html, "Palavras-chave") or ""
        return RawItem(
            source_id=self.name,
            url=endereco.text(strip=True),
            payload={**dados, "palavras_chave": re.sub(r"\[.*", "", palavras).strip(" ,")},
        )

    def _consultar(self, acao: str, **campos: str) -> HTMLParser:
        resposta = self._cliente.consultar(f"{BUSCA}/{acao}", {**_FORMULARIO, **campos})
        return HTMLParser(resposta.decode("utf-8", "replace"))


def _depois_do_rotulo(html: str | None, rotulo: str) -> str | None:
    """O texto que vem depois de "<strong>Rótulo: </strong>", até o fim do parágrafo."""
    achado = re.search(
        rf"<strong>\s*{rotulo}:?\s*</strong>(.*?)</(?:p|li)>", html or "", re.IGNORECASE | re.DOTALL
    )
    return texto_limpo(achado[1]) if achado else None


def _dia(texto: str) -> date:
    return datetime.strptime(texto[:10], "%d/%m/%Y").date()


def _autores(autoria: str | None) -> list[dict]:
    """ "Ver.(a) Fulana; Ver.(a) Beltrano" ou "Executivo. Prefeito Sicrano." """
    autores = []
    for nome in (autoria or "").split(";"):
        vereador = re.match(r"\s*Ver\.\s*\(a\)\s*(.+)", nome)
        nome = (vereador[1] if vereador else nome).strip(" .")
        if nome.startswith("Executivo"):
            nome = "Prefeitura"
        if nome:
            autores.append({"nome": nome, "partido": None, "parlamentar": bool(vereador)})
    return autores
