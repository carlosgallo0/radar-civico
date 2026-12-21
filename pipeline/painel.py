"""Os números do painel dos épicos que têm conector próprio: o resumo que o site mostra.

Cada fonte guarda a série inteira; aqui sai só o que vai no cartão. Um indicador por chave,
com o endereço de onde veio. O site cai no número conferido à mão quando a chave não vem.
"""

from collections.abc import Callable
from typing import Any

from connectors.copasa import SISTEMA
from pipeline.contas import POPULACAO

# As fontes que só servem ao painel.
FONTES = ("sejusp", "copasa")


def crimes(payload: dict[str, Any]) -> dict[str, Any]:
    """O último ano inteiro, o pior ano da série e o ano corrente contra o mesmo período antes."""
    ate_ano, ate_mes = (int(p) for p in payload["ate"].split("-"))
    meses = payload["meses"]
    inteiros = {int(ano): sum(m) for ano, m in meses.items() if len(m) == 12}
    ano = max(inteiros)
    pico = max(inteiros, key=lambda a: inteiros[a])
    parcial = None
    if ate_mes < 12 and str(ate_ano - 1) in meses:
        parcial = {
            "ano": ate_ano,
            "ate_mes": ate_mes,
            "total": sum(meses.get(str(ate_ano), [])),
            "antes": sum(meses[str(ate_ano - 1)][:ate_mes]),
        }
    return {
        "ano": ano,
        "total": inteiros[ano],
        "por_100_mil": round(inteiros[ano] / POPULACAO["bh"] * 100_000, 1),
        "pico": {"ano": pico, "total": inteiros[pico]},
        "parcial": parcial,
        "atualizado": payload.get("atualizado"),
    }


def reservatorios(payload: dict[str, Any]) -> dict[str, Any]:
    """O nível do sistema e o de cada reservatório, no dia mais novo."""
    niveis = dict(payload["niveis"])
    return {"dia": payload["dia"], "sistema": niveis.pop(SISTEMA), "reservatorios": niveis}


PREPARAR: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
    "assassinatos": crimes,
    "roubos": crimes,
    "reservatorios": reservatorios,
}


def preparar(linhas: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    painel = {}
    for linha in linhas:
        indicador = linha["payload"].get("indicador")
        if indicador in PREPARAR:
            painel[indicador] = {**PREPARAR[indicador](linha["payload"]), "url": linha["url"]}
    return painel
