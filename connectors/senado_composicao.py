"""Senado: os 81 em exercício, com o bloco, e as comissões permanentes e CPIs, com os membros.

API de dados abertos (https://legis.senado.leg.br/dadosabertos/docs/): a lista dos senadores em
exercício (já traz gênero, bloco, se é titular ou suplente e desde quando está no exercício), a
lista dos colegiados em atividade e a página de cada comissão. Umas 20 consultas por rodada.

A API converte XML em JSON: uma lista de um elemento só pode vir como objeto (`_lista`).
O robots.txt da API responde 403, mas é órgão público e vale a LAI (ADR 0015).
"""

import json
import re
from datetime import datetime
from typing import Any

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado
from connectors.leis import RespostaInesperada
from connectors.parlamento import CASAS, comissao, item, membro, parlamentar, registro

API = "https://legis.senado.leg.br/dadosabertos"
SENADORES = f"{API}/senador/lista/atual"
COLEGIADOS = f"{API}/comissao/lista/colegiados"
PAGINA_DA_COMISSAO = "https://legis.senado.leg.br/comissoes/comissao?codcol="
TIPOS = {"PERMANENTE": "permanente", "CPI": "cpi"}
GENEROS = {"Feminino": "feminino", "Masculino": "masculino"}
_TRATAMENTO = re.compile(r"^Senador(a)?\s+")


def _lista(valor: Any) -> list:
    if valor is None or valor == "":
        return []
    return valor if isinstance(valor, list) else [valor]


def nome_do_bloco(nome: str | None) -> str | None:
    """ "Bloco Parlamentar da Resistência Democrática" → "Resistência Democrática"."""
    if not nome:
        return None
    return re.sub(r"^Bloco Parlamentar (da |do |de )?", "", nome).strip() or None


def desde(mandato: dict[str, Any]) -> str | None:
    """O começo do exercício que está valendo: o que ainda não tem fim."""
    exercicios = _lista((mandato.get("Exercicios") or {}).get("Exercicio"))
    inicios = [e["DataInicio"] for e in exercicios if not e.get("DataFim")] or [
        e["DataInicio"] for e in exercicios
    ]
    return max(inicios) if inicios else None


def ler_senadores(corpo: dict[str, Any]) -> list[dict[str, Any]]:
    lista = corpo.get("ListaParlamentarEmExercicio", {}).get("Parlamentares", {})
    senadores = []
    for p in _lista(lista.get("Parlamentar")):
        ident, mandato = p["IdentificacaoParlamentar"], p.get("Mandato") or {}
        participacao = mandato.get("DescricaoParticipacao") or ""
        senadores.append(
            parlamentar(
                id=ident["CodigoParlamentar"],
                nome=ident["NomeParlamentar"],
                partido=ident.get("SiglaPartidoParlamentar"),
                uf=ident.get("UfParlamentar"),
                genero=GENEROS.get(ident.get("SexoParlamentar") or ""),
                foto=ident.get("UrlFotoParlamentar"),
                url=ident.get("UrlPaginaParlamentar")
                or f"https://www25.senado.leg.br/web/senadores/senador/-/perfil/{ident['CodigoParlamentar']}",
                condicao="suplente" if "Suplente" in participacao else "titular",
                desde=desde(mandato),
                bloco=nome_do_bloco((ident.get("Bloco") or {}).get("NomeBloco")),
            )
        )
    return senadores


def ler_colegiados(corpo: dict[str, Any]) -> list[dict[str, Any]]:
    """As comissões do Senado (não as mistas, do Congresso) que interessam: permanentes e CPIs."""
    todos = _lista(corpo.get("ListaColegiados", {}).get("Colegiados", {}).get("Colegiado"))
    return [c for c in todos if c.get("SiglaCasa") == "SF" and c.get("SiglaTipoColegiado") in TIPOS]


def ler_comissao(resumo: dict[str, Any], corpo: dict[str, Any]) -> dict[str, Any]:
    colegiados = corpo.get("ComissoesCongressoNacional", {}).get("Colegiados", {})
    pagina = next(iter(_lista(colegiados.get("Colegiado"))), None)
    if not pagina:
        raise RespostaInesperada(f"Comissão {resumo['Sigla']} sem página")
    cargos = {
        c.get("CodigoParlamentar"): c["TipoCargo"].capitalize()
        for c in _lista((pagina.get("Cargos") or {}).get("Cargo"))
        if c.get("CodigoParlamentar")
    }
    membros = []
    for bloco in _lista((pagina.get("MembrosBlocoSF") or {}).get("PartidoBloco")):
        for m in _lista((bloco.get("MembrosSF") or {}).get("Membro")):
            if not m.get("CodigoParlamentar"):  # "VAGO"
                continue
            membros.append(
                membro(
                    id=m["CodigoParlamentar"],
                    nome=_TRATAMENTO.sub("", m["NomeParlamentar"]),
                    partido=m.get("Partido"),
                    cargo=cargos.get(m["CodigoParlamentar"]),
                    suplente=m.get("TipoVaga") == "Suplente",
                )
            )
    return comissao(
        id=resumo["Codigo"],
        sigla=resumo["Sigla"],
        nome=resumo["Nome"],
        tipo=TIPOS[resumo["SiglaTipoColegiado"]],
        url=PAGINA_DA_COMISSAO + resumo["Codigo"],
        membros=membros,
    )


class ConectorSenadoComposicao:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: a lista é a de hoje, e o banco descarta o que não mudou.
        senadores = ler_senadores(self._json(SENADORES))
        lidas = [
            ler_comissao(c, self._json(f"{API}/comissao/{c['Codigo']}"))
            for c in ler_colegiados(self._json(COLEGIADOS))
        ]
        # CPI criada e ainda não instalada vem sem ninguém.
        comissoes = [c for c in lidas if c["membros"]]
        return [registro(self.name, CASAS["senado"], SENADORES, senadores, comissoes)]

    def parse(self, raw: RawItem) -> list[Item]:
        return item(raw)

    def _json(self, url: str) -> dict[str, Any]:
        return json.loads(self._cliente.obter(url, cabecalhos={"Accept": "application/json"}))
