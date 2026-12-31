"""Assembleia de Minas: os 77 em exercício e as comissões em atividade, com os membros.

API de dados abertos (https://dadosabertos.almg.gov.br/documentacao/index, que pede 1 s entre
requisições; o ClienteEducado espera mais): a lista de quem está em exercício, a lista das
comissões e a página de cada uma em atividade, que traz o gênero de cada membro. A ficha do
deputado (gênero e desde quando está no exercício) só é pedida para quem não está em nenhuma
comissão, para a rodada caber nos 6 minutos de cada fonte. Uns 30 acessos.

A foto oficial fica no portal, num endereço que o robots.txt permite. A API não diz o bloco
nem as lideranças: ficam para depois.
"""

import json
from datetime import datetime
from typing import Any

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado
from connectors.leis import RespostaInesperada
from connectors.parlamento import CASAS, comissao, item, membro, parlamentar, registro

API = "https://dadosabertos.almg.gov.br/api/v2"
PORTAL = "https://www.almg.gov.br"
EM_EXERCICIO = f"{API}/deputados/em_exercicio?formato=json"
COMISSOES = f"{API}/comissoes/pesquisa?formato=json"
FOTO = f"{PORTAL}/export/sites/portal/a-assembleia/deputados/fotos/{{id}}.jpg"
PAGINA = f"{PORTAL}/deputados/conheca_deputados/deputados-info.html?idDep={{id}}"
PAGINA_DA_COMISSAO = f"{PORTAL}/atividade-parlamentar/comissoes/comissao/?idCom={{id}}"
# tipoComissao.descricao → o tipo do Radar. Especiais (de PEC e de veto) e a Mesa ficam de fora.
TIPOS = {
    "Comissão Permanente": "permanente",
    "Comissão Extraordinária": "extraordinaria",
    "Comissão Parlamentar de Inquérito": "cpi",
}
GENEROS = {"F": "feminino", "M": "masculino"}


def _data(valor: Any) -> str | None:
    """A API escreve as datas como {"@class": "sql-timestamp", "$": "2025-02-03"}."""
    if isinstance(valor, dict):
        valor = valor.get("$")
    return str(valor)[:10] if valor else None


def ler_deputado(
    resumo: dict[str, Any], sexo: str | None, ficha: dict[str, Any] | None = None
) -> dict[str, Any]:
    ficha = ficha or {}
    return parlamentar(
        id=resumo["id"],
        nome=resumo["nome"],
        partido=resumo.get("partido") or ficha.get("partido"),
        uf="MG",
        genero=GENEROS.get(sexo or ficha.get("sexo") or ""),
        foto=FOTO.format(id=resumo["id"]),
        url=PAGINA.format(id=resumo["id"]),
        desde=_data(ficha.get("inicioSituacao")),
    )


def sexos(paginas: list[dict[str, Any]]) -> dict[str, str]:
    """O sexo de cada membro, pelo histórico das comissões: {"12193": "M"}."""
    achados = {}
    for pagina in paginas:
        for h in pagina.get("historicoMembros") or []:
            for lado in ("Titular", "Suplente"):
                id, sexo = h.get(f"idDeputado{lado}"), h.get(f"sexoDeputado{lado}")
                if id and sexo:
                    achados[str(id)] = sexo
    return achados


def em_atividade(lista: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        c
        for c in lista
        if not c.get("dataTermino") and (c.get("tipoComissao") or {}).get("descricao") in TIPOS
    ]


def ler_comissao(pagina: dict[str, Any]) -> dict[str, Any]:
    tipo = TIPOS[pagina["tipoComissao"]["descricao"]]
    return comissao(
        id=pagina["id"],
        sigla=None,
        nome=pagina.get("nomeCompleto") or pagina["nome"],
        tipo=tipo,
        url=PAGINA_DA_COMISSAO.format(id=pagina["id"]),
        membros=[
            membro(
                id=m.get("id"),
                nome=m["nome"],
                partido=m.get("partido"),
                cargo=m.get("cargo"),
                suplente=m.get("tipoMembro") == "Suplente",
            )
            for m in pagina.get("membros") or []
        ],
    )


class ConectorAlmgComposicao:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: a lista é a de hoje, e o banco descarta o que não mudou.
        lista = self._json(EM_EXERCICIO).get("list") or []
        ativas = em_atividade(self._json(COMISSOES).get("list") or [])
        paginas = [
            self._json(f"{API}/comissoes/{c['id']}?formato=json")["comissao"] for c in ativas
        ]
        sexo = sexos(paginas)
        deputados = [
            ler_deputado(d, sexo[str(d["id"])])
            if str(d["id"]) in sexo
            else ler_deputado(d, None, self._ficha(d["id"]))
            for d in lista
        ]
        comissoes = [ler_comissao(p) for p in paginas]
        return [registro(self.name, CASAS["almg"], EM_EXERCICIO, deputados, comissoes)]

    def parse(self, raw: RawItem) -> list[Item]:
        return item(raw)

    def _ficha(self, id: int) -> dict[str, Any] | None:
        """Sem a ficha, o deputado entra sem gênero: melhor que perder a lista inteira."""
        try:
            return self._json(f"{API}/deputados/{id}?formato=json").get("deputado")
        except Exception as erro:  # rede, resposta estranha
            print(f"ALMG: sem a ficha do deputado {id} ({type(erro).__name__})")
            return None

    def _json(self, url: str) -> dict[str, Any]:
        corpo = json.loads(self._cliente.obter(url, cabecalhos={"Accept": "application/json"}))
        if not isinstance(corpo, dict):
            raise RespostaInesperada(f"Resposta estranha: {url}")
        return corpo
