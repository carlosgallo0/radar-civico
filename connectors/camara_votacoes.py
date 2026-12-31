"""Câmara dos Deputados: as votações nominais do plenário, com o voto de cada deputado e a
orientação de cada bancada, inclusive a do Governo.

É a matéria-prima da concordância com o governo e com o partido
(docs/pesquisa_blocos_congresso.md). A conta fica na exportação; aqui só se guarda o que a
Câmara publicou, uma votação por registro.

API de dados abertos (https://dadosabertos.camara.leg.br/swagger/api.html):

- a lista das votações do plenário no período, em páginas de 100. Ela traz também as
  simbólicas, que são a maioria (1.203 em dezembro de 2026, 36 nominais), e não diz qual é
  qual; a descrição das nominais termina com o placar ("Sim: 365; Não: 105; Total: 471."), e
  só essas seguem;
- para cada nominal, três acessos: o detalhe (a proposição votada), os votos e as orientações.

Guarda o id, o nome, o partido e a UF de quem votou, e o voto como a Câmara escreve ("Sim",
"Não", "Abstenção", "Obstrução", "Artigo 17", que é o presidente da sessão). O e-mail e a foto
que vêm junto ficam fora (princípio 7).

A janela vai da última coleta boa (com a folga do banco) até hoje, e a API recusa mais de três
meses. Cada nominal custa uns 8 s (13 em 111 s, na leitura de 31/12/2026); para caber no
limite da coleta, no máximo `MAXIMO_DE_VOTACOES` por rodada, das mais antigas para as mais
novas: as que sobrarem caem na folga da rodada seguinte. O histórico mais antigo vem dos
arquivos anuais, numa carga à parte.
"""

import json
import re
import sys
from datetime import date, datetime, timedelta
from typing import Any
from urllib.parse import urlencode

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado
from connectors.leis import BRASILIA, RespostaInesperada

API = "https://dadosabertos.camara.leg.br/api/v2"
PORTAL = "https://www.camara.leg.br"
PLENARIO = 180  # id do órgão
JANELA_MAXIMA = timedelta(days=89)  # a API recusa mais de três meses
MAXIMO_DE_VOTACOES = 30
MAXIMO_DE_PAGINAS = 30  # dezembro de 2026 inteiro deu 13
# Uma votação que não se consegue ler fica para a próxima rodada; mais que isso é a fonte fora.
MAXIMO_DE_FALHAS = 3

_PLACAR = re.compile(r"\bSim:\s*\d+")


def nominal(descricao: str | None) -> bool:
    """Se a votação foi nominal: só essas trazem o placar na descrição."""
    return bool(_PLACAR.search(descricao or ""))


def lista(inicio: date, fim: date) -> str:
    consulta = {
        "idOrgao": PLENARIO,
        "dataInicio": inicio.isoformat(),
        "dataFim": fim.isoformat(),
        "ordem": "ASC",
        "ordenarPor": "dataHoraRegistro",
        "itens": 100,
    }
    return f"{API}/votacoes?{urlencode(consulta)}"


class ConectorCamaraVotacoes:
    def __init__(self, name: str, cliente: ClienteEducado, hoje: date | None = None):
        self.name = name
        self._cliente = cliente
        self._hoje = hoje

    def fetch(self, since: datetime) -> list[RawItem]:
        hoje = self._hoje or datetime.now(BRASILIA).date()
        inicio = max(since.astimezone(BRASILIA).date(), hoje - JANELA_MAXIMA)
        nominais = [
            v for v in self._todas_as_paginas(lista(inicio, hoje)) if nominal(v["descricao"])
        ]
        if len(nominais) > MAXIMO_DE_VOTACOES:
            print(
                f"{self.name}: {len(nominais)} votações nominais desde {inicio}; "
                f"ficam as {MAXIMO_DE_VOTACOES} mais antigas",
                file=sys.stderr,
            )
        raws, falhas = [], []
        for votacao in nominais[:MAXIMO_DE_VOTACOES]:
            try:
                raw = self._votacao(votacao)
            except (RespostaInesperada, KeyError, TypeError) as erro:
                falhas.append(f"{votacao['id']}: {erro}")
                continue
            if raw:
                raws.append(raw)
        if falhas:
            print(f"{self.name}: ficaram para depois: {'; '.join(falhas)}", file=sys.stderr)
        if len(falhas) > MAXIMO_DE_FALHAS:
            raise RespostaInesperada(f"{len(falhas)} votações sem leitura")
        return raws

    def parse(self, raw: RawItem) -> list[Item]:
        p = raw.payload
        placar = ", ".join(f"{voto} {n}" for voto, n in contar(p["votos"]).items())
        return [
            Item(
                source_id=raw.source_id,
                tipo="indicador",
                titulo=f"Câmara, votação nominal: {resumo(p['descricao'])}",
                linha_fina=placar,
                url=raw.url,
                publicado_em=datetime.fromisoformat(p["registrada_em"]).replace(tzinfo=BRASILIA),
            )
        ]

    def _votacao(self, votacao: dict[str, Any]) -> RawItem | None:
        url = f"{API}/votacoes/{votacao['id']}"
        detalhe = self._resposta(url)
        if not isinstance(detalhe, dict):
            raise RespostaInesperada(f"Detalhe sem dados: {url}")
        votos = [
            {
                "id": str(v["deputado_"]["id"]),
                "nome": " ".join(v["deputado_"]["nome"].split()),
                "partido": v["deputado_"].get("siglaPartido") or None,
                "uf": v["deputado_"].get("siglaUf"),
                "voto": v["tipoVoto"],
            }
            for v in self._lista(f"{url}/votos")
        ]
        if not votos:
            return None  # a Câmara ainda não publicou os votos: fica para a próxima rodada
        orientacoes = [
            {
                "bancada": o["siglaPartidoBloco"],
                "tipo": "partido" if o.get("codTipoLideranca") == "P" else "bloco",
                "voto": o["orientacaoVoto"],
            }
            for o in self._lista(f"{url}/orientacoes")
            if o.get("orientacaoVoto")
        ]
        payload = {
            "casa": "camara",
            "id": votacao["id"],
            "data": votacao["data"],
            "registrada_em": votacao["dataHoraRegistro"],
            "descricao": " ".join(votacao["descricao"].split()),
            "aprovada": _aprovada(votacao.get("aprovacao")),
            "abertura": detalhe.get("descUltimaAberturaVotacao"),
            "proposicoes": [_proposicao(p) for p in detalhe.get("proposicoesAfetadas") or []],
            "orientacoes": sorted(orientacoes, key=lambda o: o["bancada"]),
            "votos": sorted(votos, key=lambda v: int(v["id"])),
        }
        return RawItem(source_id=self.name, url=url, payload=payload)

    def _corpo(self, url: str) -> dict[str, Any]:
        try:
            corpo = json.loads(self._cliente.obter(url, cabecalhos={"Accept": "application/json"}))
        except json.JSONDecodeError as erro:
            raise RespostaInesperada(f"Resposta que não é JSON: {url}") from erro
        if not isinstance(corpo, dict) or "dados" not in corpo:
            raise RespostaInesperada(f"Resposta sem dados: {url}")
        return corpo

    def _resposta(self, url: str) -> Any:
        return self._corpo(url)["dados"]

    def _lista(self, url: str) -> list[dict[str, Any]]:
        dados = self._resposta(url)
        if not isinstance(dados, list):
            raise RespostaInesperada(f"Resposta sem lista: {url}")
        return dados

    def _todas_as_paginas(self, url: str) -> list[dict[str, Any]]:
        dados: list[dict[str, Any]] = []
        for _ in range(MAXIMO_DE_PAGINAS):
            corpo = self._corpo(url)
            if not isinstance(corpo["dados"], list):
                raise RespostaInesperada(f"Lista sem dados: {url}")
            dados += corpo["dados"]
            seguinte = next(
                (ln["href"] for ln in corpo.get("links", []) if ln["rel"] == "next"), None
            )
            if not seguinte:
                return dados
            url = seguinte
        raise RespostaInesperada(f"Páginas demais: {url}")


def _aprovada(aprovacao: Any) -> bool | None:
    return {1: True, 0: False}.get(aprovacao)


def _proposicao(p: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(p["id"]),
        "sigla": p.get("siglaTipo"),
        "numero": p.get("numero"),
        "ano": p.get("ano"),
        "ementa": " ".join((p.get("ementa") or "").split()) or None,
        "url": f"{PORTAL}/proposicoesWeb/fichadetramitacao?idProposicao={p['id']}",
    }


def contar(votos: list[dict[str, Any]]) -> dict[str, int]:
    """Quantos votos de cada tipo, do mais comum ao menos comum."""
    contagem: dict[str, int] = {}
    for v in votos:
        contagem[v["voto"]] = contagem.get(v["voto"], 0) + 1
    return dict(sorted(contagem.items(), key=lambda par: -par[1]))


def resumo(descricao: str) -> str:
    """A descrição sem o placar, que vai na linha fina."""
    return _PLACAR.split(descricao)[0].strip().rstrip(".") or descricao
