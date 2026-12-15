"""Senado: projetos apresentados e votados na última semana, com a situação atual.

Pela API de dados abertos (serviço `/processo`). O robots.txt dela responde 403, mas o Senado é
órgão público e vale a Lei de Acesso à Informação; a API em si responde ao nosso robô.
Ver docs/decisoes/0015-fontes-publicas-seguem-a-lai.md e 0007-casas-legislativas.md.
"""

import json
import re
from datetime import date, datetime, timedelta
from typing import Any
from urllib.parse import urlencode

from connectors.base import Item, RawItem
from connectors.feeds import texto_limpo
from connectors.http import ClienteEducado
from connectors.leis import BRASILIA, RespostaInesperada, criar_item, ler_autor, montar_texto

API = "https://legis.senado.leg.br/dadosabertos/processo"
PAGINA = "https://www25.senado.leg.br/web/atividade/materias/-/materia"
SIGLAS = ("PL", "PLP", "PEC")
DIAS = 7
MAXIMO_DE_AUTORES = 20

# A situação vem em caixa alta; as mais comuns ganham um texto que diz o que aconteceu.
SITUACOES = {
    "APROVADA": "Aprovado no Senado",
    "REMETIDA À CÂMARA DOS DEPUTADOS": "Aprovado, foi à Câmara",
    "REMETIDA À SANÇÃO": "Aprovado, foi à sanção",
    "TRANSFORMADA EM NORMA JURÍDICA": "Virou lei",
    "REJEITADA": "Rejeitado",
    "ARQUIVADA AO FINAL DA LEGISLATURA": "Arquivado",
}
_NOMES_PROPRIOS = {
    "câmara dos deputados": "Câmara dos Deputados",
    "senado federal": "Senado Federal",
    "presidência": "Presidência",
    "plenário": "Plenário",
}
_IDENTIFICACAO = re.compile(r"^(?P<sigla>[A-Z]+) (?P<numero>\d+)/(?P<ano>\d{4})\b")


def hoje_em_bh() -> date:
    return datetime.now(BRASILIA).date()


class ConectorSenado:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: a semana inteira é relida, porque a situação muda.
        hoje = hoje_em_bh()
        inicio = (hoje - timedelta(days=DIAS)).isoformat()
        por_codigo: dict[int, dict[str, Any]] = {}
        for sigla in SIGLAS:
            for filtro in ("Apresentacao", "Deliberacao"):
                consulta = {
                    "sigla": sigla,
                    f"dataInicio{filtro}": inicio,
                    f"dataFim{filtro}": hoje.isoformat(),
                }
                for processo in self._processos(consulta):
                    por_codigo[processo["codigoMateria"]] = processo
        return [
            self._raw(p) for p in por_codigo.values() if _IDENTIFICACAO.match(p["identificacao"])
        ]

    def parse(self, raw: RawItem) -> list[Item]:
        return [criar_item(raw)]

    def _processos(self, consulta: dict[str, str]) -> list[dict[str, Any]]:
        url = f"{API}?{urlencode(consulta)}"
        resposta = json.loads(self._cliente.obter(url, {"Accept": "application/json"}))
        if not isinstance(resposta, list):
            raise RespostaInesperada(f"A API do Senado não devolveu uma lista: {url}")
        return resposta

    def _raw(self, processo: dict[str, Any]) -> RawItem:
        partes = _IDENTIFICACAO.match(processo["identificacao"])
        autoria = texto_limpo(processo.get("autoria")) or ""
        payload = montar_texto(
            sigla=partes["sigla"],
            numero=int(partes["numero"]),
            ano=partes["ano"],
            ementa=processo.get("ementa"),
            # A data da última novidade: um projeto antigo votado hoje é notícia de hoje.
            data=date.fromisoformat(
                processo.get("dataDeliberacao") or processo["dataApresentacao"]
            ),
            autores=[ler_autor(a) for a in autoria.split(", ")[:MAXIMO_DE_AUTORES] if a],
        )
        payload["situacao"] = situacao(processo.get("situacaoAtual"), processo.get("tramitando"))
        return RawItem(
            source_id=self.name, url=f"{PAGINA}/{processo['codigoMateria']}", payload=payload
        )


def situacao(texto: str | None, tramitando: str | None = None) -> str:
    """ "AGUARDANDO DESPACHO" → "Aguardando despacho"."""
    if not texto:
        return "Em tramitação" if tramitando == "Sim" else "Apresentado"
    texto = texto.strip().upper()
    if texto in SITUACOES:
        return SITUACOES[texto]
    frase = texto.lower()
    for minusculo, certo in _NOMES_PROPRIOS.items():
        frase = frase.replace(minusculo, certo)
    return frase[0].upper() + frase[1:]
