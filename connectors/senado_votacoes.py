"""Senado: as votações nominais abertas do plenário, com o voto de cada senador e a orientação
de cada liderança, inclusive a do Governo.

Par do `camara_votacoes`, no mesmo formato: é a matéria-prima da concordância com o governo
(docs/pesquisa_blocos_congresso.md). A conta fica na exportação.

API de dados abertos (https://legis.senado.leg.br/dadosabertos/docs/), dois acessos por rodada:

- `votacao?dataInicio&dataFim`: as votações do período, cada uma com os 81 votos (2026 inteiro
  coube em 1,7 MB);
- `plenario/votacao/orientacaoBancada/{inicio}/{fim}`: a orientação das lideranças, ligada à
  votação pelo `sequencialVotacao`.

**Votação secreta fica fora, inteira.** Em 2026 foram 40 das 88, quase todas de autoridades. A
API marca o voto delas só como "Votou"; o Radar não guarda e não tenta deduzir nada delas.

Guarda o código, o nome, o partido e a UF de quem votou, e o voto como o Senado escreve ("Sim",
"Não", "Abstenção", "P-NRV" para presente sem voto, "Presidente (art. 51 RISF)", e as siglas de
ausência: "AP", "LS", "MIS", "NCom"). O sexo, que vem junto, fica com o `senado_composicao`.
A orientação vem em caixa-alta ("SIM", "NÃO", "LIVRE") e é gravada como a da Câmara ("Sim",
"Não", "Liberado").

O robots.txt da API responde 403, mas é órgão público e vale a LAI (ADR 0015).
"""

import json
from datetime import date, datetime
from typing import Any
from urllib.parse import urlencode

from connectors.base import Item, RawItem
from connectors.camara_votacoes import contar
from connectors.http import ClienteEducado
from connectors.leis import BRASILIA, RespostaInesperada

API = "https://legis.senado.leg.br/dadosabertos"
MATERIA = "https://www25.senado.leg.br/web/atividade/materias/-/materia"
ORIENTACAO = {"SIM": "Sim", "NÃO": "Não", "NAO": "Não", "LIVRE": "Liberado"}
RESULTADO = {"A": True, "R": False}
# Lideranças que não são de partido; o resto é partido.
BLOCOS = {"Governo", "Oposição", "Maioria", "Minoria", "B.Feminina"}


def votacoes(inicio: date, fim: date) -> str:
    consulta = {"dataInicio": inicio.isoformat(), "dataFim": fim.isoformat()}
    return f"{API}/votacao?{urlencode(consulta)}"


def orientacoes(inicio: date, fim: date) -> str:
    return f"{API}/plenario/votacao/orientacaoBancada/{inicio:%Y%m%d}/{fim:%Y%m%d}"


class ConectorSenadoVotacoes:
    def __init__(self, name: str, cliente: ClienteEducado, hoje: date | None = None):
        self.name = name
        self._cliente = cliente
        self._hoje = hoje

    def fetch(self, since: datetime) -> list[RawItem]:
        hoje = self._hoje or datetime.now(BRASILIA).date()
        inicio = min(since.astimezone(BRASILIA).date(), hoje)
        lidas = self._json(votacoes(inicio, hoje))
        if not isinstance(lidas, list):
            raise RespostaInesperada(f"Votações sem lista: {votacoes(inicio, hoje)}")
        abertas = [v for v in lidas if v.get("votacaoSecreta") == "N"]
        if not abertas:
            return []
        lideres = self._json(orientacoes(inicio, hoje))
        if not isinstance(lideres, dict) or not isinstance(lideres.get("votacoes"), list):
            raise RespostaInesperada(f"Orientações sem lista: {orientacoes(inicio, hoje)}")
        por_sequencial = {o["sequencialVotacao"]: o for o in lideres["votacoes"]}
        raws = []
        for v in abertas:
            raw = self._votacao(v, por_sequencial.get(v["sequencialVotacao"]) or {})
            if raw:
                raws.append(raw)
        return raws

    def parse(self, raw: RawItem) -> list[Item]:
        p = raw.payload
        placar = ", ".join(f"{voto} {n}" for voto, n in contar(p["votos"]).items())
        quando = p["registrada_em"] or f"{p['data']}T00:00:00"
        return [
            Item(
                source_id=raw.source_id,
                tipo="indicador",
                titulo=f"Senado: {p['descricao'].rstrip('.')}",
                linha_fina=placar,
                url=raw.url,
                publicado_em=datetime.fromisoformat(quando).replace(tzinfo=BRASILIA),
            )
        ]

    def _votacao(self, v: dict[str, Any], lider: dict[str, Any]) -> RawItem | None:
        votos = [
            {
                "id": str(voto["codigoParlamentar"]),
                "nome": " ".join(voto["nomeParlamentar"].split()),
                "partido": voto.get("siglaPartidoParlamentar") or None,
                "uf": voto.get("siglaUFParlamentar"),
                "voto": voto["siglaVotoParlamentar"],
            }
            for voto in v.get("votos") or []
            if voto.get("siglaVotoParlamentar")
        ]
        if not votos:
            return None  # o Senado ainda não publicou os votos: fica para a próxima rodada
        orientacoes = [
            {
                "bancada": o["partido"],
                "tipo": "bloco" if o["partido"] in BLOCOS else "partido",
                "voto": ORIENTACAO.get(o["voto"].upper(), o["voto"]),
            }
            for o in lider.get("orientacoesLideranca") or []
            if o.get("partido") and o.get("voto")
        ]
        payload = {
            "casa": "senado",
            "id": str(v["codigoSessaoVotacao"]),
            "data": v["dataSessao"],
            "registrada_em": lider.get("dataInicioVotacao"),
            "descricao": " ".join(v["descricaoVotacao"].split()),
            "aprovada": RESULTADO.get(v.get("resultadoVotacao")),
            "proposicoes": [
                {
                    "id": str(v["codigoMateria"]),
                    "sigla": v.get("sigla"),
                    "numero": v.get("numero"),
                    "ano": v.get("ano"),
                    "ementa": " ".join((v.get("ementa") or "").split()) or None,
                    "url": f"{MATERIA}/{v['codigoMateria']}",
                }
            ],
            "orientacoes": sorted(orientacoes, key=lambda o: o["bancada"]),
            "votos": sorted(votos, key=lambda x: int(x["id"])),
        }
        # Uma página por matéria; a âncora separa as votações dela (1º e 2º turno, emendas).
        url = f"{MATERIA}/{v['codigoMateria']}#votacao-{v['codigoSessaoVotacao']}"
        return RawItem(source_id=self.name, url=url, payload=payload)

    def _json(self, url: str) -> Any:
        try:
            return json.loads(self._cliente.obter(url, cabecalhos={"Accept": "application/json"}))
        except json.JSONDecodeError as erro:
            raise RespostaInesperada(f"Resposta que não é JSON: {url}") from erro
