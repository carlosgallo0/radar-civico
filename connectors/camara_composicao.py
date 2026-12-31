"""Câmara dos Deputados: os 513 em exercício e as comissões permanentes, com os membros.

API de dados abertos (https://dadosabertos.camara.leg.br/swagger/api.html): a lista dos
deputados, a das deputadas (a lista não traz o gênero; a busca por sexo traz), as comissões
permanentes e os membros de cada uma, que vêm em páginas de 100. Uns 65 acessos por rodada.

A Câmara não diz em que bloco cada deputado está (os blocos são de partidos, e a API os lista
sem os partidos) e põe as lideranças numa lista de 3 mil cargos com o histórico inteiro: os dois
ficam para depois.
"""

import json
from datetime import datetime
from typing import Any

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado
from connectors.leis import RespostaInesperada
from connectors.parlamento import CASAS, comissao, item, membro, parlamentar, registro

API = "https://dadosabertos.camara.leg.br/api/v2"
PORTAL = "https://www.camara.leg.br"
DEPUTADOS = f"{API}/deputados?itens=1000&ordem=ASC&ordenarPor=nome"
DEPUTADAS = f"{API}/deputados?siglaSexo=F&itens=1000"
PERMANENTES = f"{API}/orgaos?codTipoOrgao=2&itens=100"
# Títulos de quem é da comissão sem cargo; o resto ("Presidente", "1º Vice-Presidente") é cargo.
SEM_CARGO = {"Titular", "Suplente"}


class ConectorCamaraComposicao:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: a lista é a de hoje, e o banco descarta o que não mudou.
        mulheres = {d["id"] for d in self._dados(DEPUTADAS)}
        deputados = [
            parlamentar(
                id=d["id"],
                nome=d["nome"],
                partido=d.get("siglaPartido"),
                uf=d.get("siglaUf"),
                genero="feminino" if d["id"] in mulheres else "masculino",
                foto=d.get("urlFoto"),
                url=f"{PORTAL}/deputados/{d['id']}",
            )
            for d in self._dados(DEPUTADOS)
        ]
        comissoes = [self._comissao(o) for o in self._dados(PERMANENTES)]
        return [registro(self.name, CASAS["camara"], DEPUTADOS, deputados, comissoes)]

    def parse(self, raw: RawItem) -> list[Item]:
        return item(raw)

    def _comissao(self, orgao: dict[str, Any]) -> dict[str, Any]:
        url = f"{API}/orgaos/{orgao['id']}/membros?itens=100"
        membros = [
            membro(
                id=m["id"],
                nome=m["nome"],
                partido=m.get("siglaPartido"),
                cargo=None if m["titulo"] in SEM_CARGO else m["titulo"],
                suplente=m["titulo"] == "Suplente",
            )
            for m in self._todas_as_paginas(url)
            if not m.get("dataFim")
        ]
        return comissao(
            id=orgao["id"],
            sigla=orgao["sigla"],
            nome=orgao["nome"],
            tipo="permanente",
            url=f"{PORTAL}/{orgao['sigla']}",
            membros=membros,
        )

    def _resposta(self, url: str) -> dict[str, Any]:
        corpo = json.loads(self._cliente.obter(url, cabecalhos={"Accept": "application/json"}))
        if not isinstance(corpo.get("dados"), list):
            raise RespostaInesperada(f"Resposta sem dados: {url}")
        return corpo

    def _dados(self, url: str) -> list[dict[str, Any]]:
        dados = self._resposta(url)["dados"]
        if not dados:
            raise RespostaInesperada(f"Lista vazia: {url}")
        return dados

    def _todas_as_paginas(self, url: str) -> list[dict[str, Any]]:
        dados: list[dict[str, Any]] = []
        for _ in range(20):  # nenhuma comissão chega a 2.000 membros
            corpo = self._resposta(url)
            dados += corpo["dados"]
            seguinte = next(
                (ln["href"] for ln in corpo.get("links", []) if ln["rel"] == "next"), None
            )
            if not seguinte:
                return dados
            url = seguinte
        raise RespostaInesperada(f"Páginas demais: {url}")
