"""Assembleia Legislativa de MG: projetos em tramitação e normas, pela API oficial.

Documentação: https://dadosabertos.almg.gov.br/documentacao/index (pede 1 s entre requisições;
o ClienteEducado espera mais que isso).
"""

import json
import re
from datetime import datetime

from connectors.base import Item, RawItem
from connectors.feeds import LIMITE_LINHA_FINA, texto_limpo
from connectors.http import ClienteEducado
from connectors.leis import SEM_EMENTA, SITUACOES, RespostaInesperada, criar_item, especie

API = "https://dadosabertos.almg.gov.br/api/v2"
PORTAL = "https://www.almg.gov.br"

# sigla → quantos buscar
PROJETOS = {"PL": 50, "PLC": 10, "PEC": 10}
NORMAS = {"LEI": 50, "LCP": 5, "DEC": 10}


class ConectorAlmg:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: um projeto antigo muda de situação, e queremos ver a mudança.
        # O banco descarta o que não mudou.
        raws = []
        for sigla, quantos in PROJETOS.items():
            caminho = f"proposicoes/pesquisa/direcionada?formato=json&tp={quantos}"
            raws += [self._projeto(p) for p in self._lista(f"{caminho}&tipo={sigla}&ord=0")]
        for sigla, quantos in NORMAS.items():
            caminho = f"legislacao/mineira/pesquisa/direcionada?formato=json&tp={quantos}"
            raws += [self._norma(n) for n in self._lista(f"{caminho}&tipo={sigla}")]
        return raws

    def parse(self, raw: RawItem) -> list[Item]:
        return [criar_item(raw)]

    def _lista(self, consulta: str) -> list[dict]:
        resultado = json.loads(self._cliente.obter(f"{API}/{consulta}")).get("resultado", {})
        itens = resultado.get("listaItem")
        if resultado.get("erro") or not itens:
            raise RespostaInesperada(f"Nenhum resultado em {consulta}")
        return itens

    def _projeto(self, p: dict) -> RawItem:
        sigla, numero, ano = p["siglaTipoProjeto"], p["numero"], p["ano"]
        return RawItem(
            source_id=self.name,
            url=f"{PORTAL}/atividade-parlamentar/projetos-de-lei/texto/"
            f"?tipo={sigla}&num={numero}&ano={ano}",
            payload={
                "sigla": sigla,
                "numero": numero,
                "ano": ano,
                "ementa": texto_limpo(p.get("ementa") or p.get("assunto")) or SEM_EMENTA,
                "resumo": texto_limpo(p.get("resumo"), LIMITE_LINHA_FINA),
                "autores": _autores(p),
                "situacao": texto_limpo(p.get("situacao")),
                "temas": _temas(p.get("indexacao")),
                "data": p.get("dataPublicacao") or p["dataUltimaAcao"],
            },
        )

    def _norma(self, n: dict) -> RawItem:
        sigla, numero, ano = n["tipo"], n["numero"], n["ano"]
        dia = datetime.strptime(n["data"], "%Y%m%d").date()
        return RawItem(
            source_id=self.name,
            url=f"{PORTAL}/legislacao-mineira/texto/{sigla}/{numero}/{ano}/",
            payload={
                "sigla": sigla,
                "numero": numero,
                "ano": ano,
                "ementa": texto_limpo(n.get("ementa")) or SEM_EMENTA,
                "resumo": texto_limpo(n.get("resumo"), LIMITE_LINHA_FINA),
                "autores": [],
                "situacao": SITUACOES[especie(sigla)],
                "temas": _temas(n.get("indexacao")),
                "data": dia.isoformat(),
            },
        )


def _autores(p: dict) -> list[dict[str, str | None]]:
    if estruturados := p.get("autoresEstruturados"):
        return [{"nome": a["nome"], "partido": a.get("partido")} for a in estruturados]
    nomes = (texto_limpo(linha) for linha in (p.get("autor") or "").splitlines())
    return [{"nome": nome, "partido": None} for nome in nomes if nome]


def _temas(indexacao: str | None) -> list[str]:
    """Só o primeiro nível: "/Tema/Saúde Pública/Doença/..." vira "Saúde Pública"."""
    achados = re.findall(r"/Tema/([^/]+)", indexacao or "")
    limpos = (texto_limpo(t) for t in achados)
    return list(dict.fromkeys(t for t in limpos if t))
