"""Câmara dos Deputados: projetos, pela API oficial, e leis federais, pela busca do portal.

Documentação da API: https://dadosabertos.camara.leg.br/swagger/api.html. As leis não estão na
API; a busca de legislação do portal, que o robots.txt permite, traz as 20 mais recentes de
cada tipo.
"""

import json
import re
from datetime import date, datetime
from typing import Any
from urllib.parse import urlencode

from selectolax.lexbor import LexborHTMLParser as HTMLParser

from connectors.base import Item, RawItem
from connectors.datas import MESES
from connectors.feeds import texto_limpo
from connectors.http import ClienteEducado
from connectors.leis import RespostaInesperada, criar_item, montar_texto

API = "https://dadosabertos.camara.leg.br/api/v2"
PORTAL = "https://www.camara.leg.br"

# sigla → quantos buscar. Chegam uns 30 projetos de lei por dia de trabalho, e cada um pede dois
# acessos: mais que isso não cabe no limite de tempo da coleta.
PROJETOS = {"PL": 35, "PLP": 3, "PEC": 3, "MPV": 3}
NORMAS = {
    "LEI": "Lei Ordinária",
    "LCP": "Lei Complementar",
    "EMC": "Emenda Constitucional",
    "DEC": "Decreto",
}
DEPUTADO = 10000  # código do tipo de autor
MAXIMO_DE_AUTORES = 20  # uma PEC tem quase 200

# .../legin/fed/lei/2026/lei-15580-9-dezembro-2026-800452-norma-pl.html
_ENDERECO_DA_NORMA = re.compile(r"/legin/.*/\D+-(\d+)-(\d{1,2})-([a-zç]+)-(\d{4})-\d+-")
_MESES = MESES | {"marco": MESES["março"]}


class ConectorCamaraDeputados:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente
        self._deputados: dict[str, dict] = {}

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: o banco descarta o que já tem.
        raws = [self._projeto(p) for p in self._projetos()]
        for sigla in NORMAS:
            raws += self._normas(sigla)
        return raws

    def parse(self, raw: RawItem) -> list[Item]:
        return [criar_item(raw)]

    # Projetos ----------------------------------------------------------------------------

    def _projetos(self) -> list[dict]:
        self._deputados = {d["uri"]: d for d in self._dados("deputados?itens=1000")}
        achados = []
        for sigla, quantos in PROJETOS.items():
            consulta = {
                "siglaTipo": sigla, "itens": quantos, "ordem": "DESC", "ordenarPor": "id",
            }  # fmt: skip
            projetos = self._dados(f"proposicoes?{urlencode(consulta)}")
            if not projetos:
                raise RespostaInesperada(f"Nenhum {sigla} na API")
            achados += projetos
        return achados

    def _projeto(self, p: dict) -> RawItem:
        autores = self._dados(f"proposicoes/{p['id']}/autores")
        temas = self._dados(f"proposicoes/{p['id']}/temas")
        return RawItem(
            source_id=self.name,
            url=f"{PORTAL}/proposicoesWeb/fichadetramitacao?idProposicao={p['id']}",
            payload=montar_texto(
                sigla=p["siglaTipo"],
                numero=p["numero"],
                ano=p["ano"],
                ementa=p["ementa"],
                data=date.fromisoformat(p["dataApresentacao"][:10]),
                autores=self._autores(autores),
                temas=sorted({t["tema"] for t in temas}),
            ),
        )

    def _autores(self, autores: list[dict]) -> list[dict[str, Any]]:
        proponentes = [a for a in autores if a.get("proponente")] or autores
        proponentes.sort(key=lambda a: a.get("ordemAssinatura") or 0)
        return [self._autor(a) for a in proponentes[:MAXIMO_DE_AUTORES]]

    def _autor(self, a: dict) -> dict[str, Any]:
        # Quem já saiu da Câmara não está na lista de deputados: fica sem partido.
        deputado = self._deputados.get(a["uri"])
        return {
            "nome": a["nome"],
            "partido": f"{deputado['siglaPartido']}/{deputado['siglaUf']}" if deputado else None,
            "parlamentar": a.get("codTipo") == DEPUTADO,
        }

    def _dados(self, consulta: str) -> list[dict]:
        dados = json.loads(self._cliente.obter(f"{API}/{consulta}")).get("dados")
        if dados is None:
            raise RespostaInesperada(f"Resposta sem dados em {consulta}")
        return dados

    # Leis --------------------------------------------------------------------------------

    def _normas(self, sigla: str) -> list[RawItem]:
        consulta = urlencode({"tipo": NORMAS[sigla], "ordenacao": "data:DESC"})
        html = self._cliente.obter(f"{PORTAL}/legislacao/busca?{consulta}")
        raws = []
        for norma in HTMLParser(html.decode("utf-8", "replace")).css(".busca-resultados__item"):
            link = norma.css_first(".busca-resultados__cabecalho a")
            endereco = (link.attributes.get("href") if link else None) or ""
            achado = _ENDERECO_DA_NORMA.search(endereco)
            if not achado:
                continue
            numero, dia, mes, ano = achado.groups()
            ementa = norma.css_first(".busca-resultados__descricao")
            texto = texto_limpo(ementa.text()) if ementa else None
            raws.append(
                RawItem(
                    source_id=self.name,
                    url=endereco,
                    payload=montar_texto(
                        sigla=sigla,
                        numero=numero,
                        ano=ano,
                        ementa=re.sub(r"^Ementa:\s*", "", texto or ""),
                        data=date(int(ano), _MESES[mes], int(dia)),
                    ),
                )
            )
        if not raws:
            raise RespostaInesperada(f"Nenhum resultado na busca por {NORMAS[sigla]}")
        return raws
