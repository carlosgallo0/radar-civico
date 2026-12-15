"""Diário Oficial do Município de BH, pela API que alimenta o site (api-dom.pbh.gov.br).

O robots.txt da API fecha tudo, mas o DOM é de órgão público e segue a Lei de Acesso à
Informação (docs/decisoes/0015-fontes-publicas-seguem-a-lai.md). As rotas são as que o próprio
site chama, sem login.

Só os atos do Executivo que dizem o que a Prefeitura decide, compra e contrata: decretos, leis,
vetos, portarias, licitações, contratos e chamamentos. Ficam de fora notificações, autos de
infração, concursos e processos seletivos, que trazem nomes de cidadãos (princípio 7).
"""

import json
import re
from collections.abc import Iterator
from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from selectolax.lexbor import LexborHTMLParser as HTMLParser

from connectors.base import Item, RawItem
from connectors.feeds import texto_limpo
from connectors.http import ClienteEducado

API = "https://api-dom.pbh.gov.br/api/v1"
SITE = "https://dom-web.pbh.gov.br"
BRASILIA = ZoneInfo("America/Sao_Paulo")

# Categoria do DOM → como o Radar chama. As outras não entram.
CATEGORIAS = {
    "DECRETO": "Decreto",
    "LEI": "Lei",
    "PROPOSIÇÃO DE LEI": "Veto",  # o DOM só publica a proposição quando o prefeito veta
    "PORTARIA": "Portaria",
    "LICITAÇÃO": "Licitação",
    "EXTRATO": "Contrato",
    "CHAMAMENTO PÚBLICO": "Chamamento",
}
# A coleta é diária; olhar uns dias para trás cobre feriado e coleta perdida.
DIAS_PARA_TRAS = 3
# Cada ato é uma requisição: o teto mantém a fonte dentro do limite de tempo da coleta.
MAXIMO_DE_ATOS = 90
TAMANHO_DO_RESUMO = 280

_PREAMBULO = re.compile(
    r"^(O|A) (PREFEIT|VICE-PREFEIT|SECRET[AÁ]RI|PRESIDENTE|C[AÂ]MARA|SUBSECRET|DIRETOR|PROCURADOR)",
    re.IGNORECASE,
)
# "OBJETO: …", "Objeto do Contrato: …", "que tem por objeto a contratação de …"
_OBJETO = re.compile(r"\bobjeto\b(?:\s+d[oa]\s+\w+)?\s*(?::|é)?\s*(.+)", re.IGNORECASE)
# Decreto sem ementa (os de crédito suplementar) começa direto no artigo.
_ARTIGO_1 = re.compile(r"^Art\.?\s*1\s*[ºo°]?\.?\s*[–—-]?\s*", re.IGNORECASE)
# Extratos que não são de contrato.
_NAO_E_CONTRATO = re.compile(r"VIAGE(M|NS) OFICI", re.IGNORECASE)


class RespostaInesperada(Exception):
    """A API respondeu, mas não no formato esperado."""


class ConectorDomBH:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        hoje = hoje_em_bh()
        inicio = max(since.astimezone(BRASILIA).date(), hoje - timedelta(days=DIAS_PARA_TRAS))
        atos = [
            (edicao, ato)
            for dia in _dias(inicio, hoje)
            for edicao in self._edicoes(dia)
            for ato in atos_que_interessam(self._json(f"{API}/edicoes/{edicao['id']}/sumario"))
        ]
        return [self._ato(edicao, ato) for edicao, ato in atos[-MAXIMO_DE_ATOS:]]

    def parse(self, raw: RawItem) -> list[Item]:
        dados = raw.payload
        return [
            Item(
                source_id=raw.source_id,
                tipo="ato_oficial",
                titulo=dados["resumo"] or dados["numero"],
                linha_fina=f"{dados['categoria']} · {dados['numero']} · {dados['orgao']}",
                url=raw.url,
                publicado_em=datetime.combine(
                    date.fromisoformat(dados["data"]), time(0, 1), BRASILIA
                ),
            )
        ]

    def _edicoes(self, dia: date) -> list[dict[str, Any]]:
        return self._json(f"{API}/edicoes/buscarpublicacaopordata?data={dia.isoformat()}")

    def _json(self, url: str) -> Any:
        resposta = json.loads(self._cliente.obter(url))
        if not isinstance(resposta, dict) or not resposta.get("success") or "data" not in resposta:
            raise RespostaInesperada(f"Resposta sem dados: {url}")
        return resposta["data"]

    def _ato(self, edicao: dict[str, Any], ato: dict[str, Any]) -> RawItem:
        completo = self._json(f"{API}/edicoes/atos/{ato['id']}/publicado")
        categoria = CATEGORIAS[ato["categoria"]["nome_categoria"]]
        conteudo = completo.get("conteudo_html") or ""
        if categoria == "Veto":
            categoria = tipo_de_veto(conteudo)
        return RawItem(
            source_id=self.name,
            url=f"{SITE}/visualizacao/ato/{ato['id']}",
            payload={
                "categoria": categoria,
                "numero": texto_limpo(completo.get("titulo_ato")) or ato["descricao"],
                "resumo": resumir(categoria, conteudo),
                "orgao": ato["orgao"]["sigla_orgao"],
                "orgao_nome": ato["orgao"]["nome_orgao"],
                "data": edicao["dt_publicacao"],
                "edicao": edicao["numero_edicao"],
            },
        )


def hoje_em_bh() -> date:
    return datetime.now(BRASILIA).date()


def _dias(inicio: date, fim: date) -> Iterator[date]:
    while inicio <= fim:
        yield inicio
        inicio += timedelta(days=1)


def atos_que_interessam(sumario: list[dict[str, Any]]) -> Iterator[dict[str, Any]]:
    """Os atos do Executivo nas categorias do Radar, na ordem do sumário.

    O sumário é uma árvore de órgãos; a Câmara de BH também publica no DOM, mas os atos dela
    são do Legislativo e ficam de fora.
    """
    for no in sumario:
        if no.get("tipo") == "A":
            if (
                no["categoria"]["nome_categoria"] in CATEGORIAS
                and no["orgao"]["sigla_orgao"] != "CMBH"
                and not _NAO_E_CONTRATO.search(no.get("descricao") or "")
            ):
                yield no
        elif not (no.get("descricao") or "").startswith("CMBH"):
            yield from atos_que_interessam(no.get("filhos") or [])


def tipo_de_veto(conteudo_html: str) -> str:
    parcial = re.search(r"\bVeto,? parcialmente\b", conteudo_html, re.IGNORECASE)
    return "Veto parcial" if parcial else "Veto total"


def _sem_caixa_alta(texto: str | None) -> str | None:
    """ "AQUISIÇÃO DE KIT LANCHE" vira "Aquisição de kit lanche"."""
    if texto and texto.isupper():
        return texto[0] + texto[1:].lower()
    return texto


def paragrafos(conteudo_html: str) -> list[str]:
    html = HTMLParser(conteudo_html)
    textos = (texto_limpo(p.text(separator=" ")) for p in html.css("p, li, td"))
    return [t for t in textos if t]


def resumir(categoria: str, conteudo_html: str) -> str | None:
    """A ementa das normas; o objeto das compras e contratos."""
    textos = paragrafos(conteudo_html)
    if categoria in ("Licitação", "Contrato", "Chamamento"):
        for texto in textos:
            if achado := _OBJETO.search(texto):
                return _sem_caixa_alta(texto_limpo(achado.group(1), TAMANHO_DO_RESUMO))
        return None
    # Normas: a ementa é o primeiro parágrafo depois do título que tem letra minúscula e não é o
    # "O PREFEITO DE BELO HORIZONTE, no exercício..." que abre o texto.
    for texto in textos[1:]:
        if re.search(r"[a-zà-ü]", texto) and not _PREAMBULO.match(texto):
            return texto_limpo(_ARTIGO_1.sub("", texto), TAMANHO_DO_RESUMO)
    return None
