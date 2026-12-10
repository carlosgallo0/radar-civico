"""Assembleia Legislativa de MG: projetos em tramitação e normas, pela API oficial.

Documentação: https://dadosabertos.almg.gov.br/documentacao/index (pede 1 s entre requisições;
o ClienteEducado espera mais que isso).
"""

import json
import re
from datetime import UTC, date, datetime, time, timedelta, timezone
from typing import Any

from connectors.base import Item, RawItem, TipoItem
from connectors.feeds import LIMITE_LINHA_FINA, texto_limpo
from connectors.http import ClienteEducado

API = "https://dadosabertos.almg.gov.br/api/v2"
PORTAL = "https://www.almg.gov.br"
BRASILIA = timezone(timedelta(hours=-3))

# sigla na API → (nome para gente, tipo no nosso banco, quantos buscar)
PROJETOS: dict[str, tuple[str, TipoItem, int]] = {
    "PL": ("Projeto de lei", "proposicao", 50),
    "PLC": ("Projeto de lei complementar", "proposicao", 10),
    "PEC": ("Proposta de emenda à Constituição", "proposicao", 10),
}
NORMAS: dict[str, tuple[str, TipoItem, int]] = {
    "LEI": ("Lei", "lei", 50),
    "LCP": ("Lei complementar", "lei", 5),
    "DEC": ("Decreto", "ato_oficial", 10),
}


class RespostaInesperada(Exception):
    """A API respondeu algo que não é a lista pedida: provavelmente mudou."""


class ConectorAlmg:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: um projeto antigo muda de situação, e queremos ver a mudança.
        # O banco descarta o que não mudou.
        raws = []
        for sigla, (_, _, quantos) in PROJETOS.items():
            caminho = f"proposicoes/pesquisa/direcionada?formato=json&tp={quantos}"
            raws += [self._projeto(p) for p in self._lista(f"{caminho}&tipo={sigla}&ord=0")]
        for sigla, (_, _, quantos) in NORMAS.items():
            caminho = f"legislacao/mineira/pesquisa/direcionada?formato=json&tp={quantos}"
            raws += [self._norma(n) for n in self._lista(f"{caminho}&tipo={sigla}")]
        return raws

    def parse(self, raw: RawItem) -> list[Item]:
        dados = raw.payload
        _, tipo, _ = (PROJETOS | NORMAS)[dados["sigla"]]
        dia = date.fromisoformat(dados["data"])
        return [
            Item(
                source_id=raw.source_id,
                tipo=tipo,
                titulo=f"{rotulo(dados)}: {dados['ementa']}",
                linha_fina=dados["resumo"],
                url=raw.url,
                # A API só dá o dia; meio-dia em Brasília evita cair na véspera.
                publicado_em=datetime.combine(dia, time(12), BRASILIA).astimezone(UTC),
            )
        ]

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
                "ementa": texto_limpo(p.get("ementa") or p.get("assunto")) or "(sem ementa)",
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
                "ementa": texto_limpo(n.get("ementa")) or "(sem ementa)",
                "resumo": texto_limpo(n.get("resumo"), LIMITE_LINHA_FINA),
                "autores": [],
                "situacao": "Publicado" if sigla == "DEC" else "Virou lei",
                "temas": _temas(n.get("indexacao")),
                "data": dia.isoformat(),
            },
        )


def rotulo(dados: dict[str, Any]) -> str:
    """Ex.: "Projeto de lei 6.344/2026"."""
    nome, _, _ = (PROJETOS | NORMAS)[dados["sigla"]]
    numero = f"{int(dados['numero']):,}".replace(",", ".")
    return f"{nome} {numero}/{dados['ano']}"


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
