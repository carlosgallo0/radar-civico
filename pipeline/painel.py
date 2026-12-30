"""Os números do painel dos épicos que têm conector próprio: o resumo que o site mostra.

Cada fonte guarda a série inteira; aqui sai só o que vai no cartão. Um indicador por chave,
com o endereço de onde veio. O site cai no número conferido à mão quando a chave não vem.
O calor vem num registro por ano; os outros, num registro só.
"""

from collections import defaultdict
from collections.abc import Callable
from typing import Any

from connectors.copasa import SISTEMA
from connectors.inmet_historico import PAGINA as DADOS_HISTORICOS
from pipeline.contas import POPULACAO

# As fontes que só servem ao painel.
FONTES = ("sejusp", "copasa", "inmet_historico")
# Quantos anos de calor o cartão mostra.
ANOS_DE_CALOR = 3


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


def calor(linhas: list[dict[str, Any]]) -> dict[str, Any]:
    """Os dias de calor forte dos últimos anos e o ano corrente contra o mesmo período antes."""
    por_ano = {linha["payload"]["ano"]: linha for linha in linhas}
    anos = sorted(por_ano)[-ANOS_DE_CALOR:]
    corrente = por_ano[anos[-1]]["payload"]
    parcial = None
    anterior = por_ano.get(corrente["ano"] - 1)
    if not corrente["ate"].endswith("-12-31") and anterior:
        ate = corrente["ate"][5:]
        parcial = {
            "ano": corrente["ano"],
            "ate": corrente["ate"],
            "total": len(corrente["quentes"]),
            "antes": sum(dia <= ate for dia in anterior["payload"]["quentes"]),
        }
    return {
        "anos": [
            {
                "ano": ano,
                "total": len(por_ano[ano]["payload"]["quentes"]),
                "ate": por_ano[ano]["payload"]["ate"],
                "dias_medidos": por_ano[ano]["payload"]["dias_medidos"],
            }
            for ano in anos
        ],
        "parcial": parcial,
        # Para o calendário: a máxima de cada dia. Os registros antigos não têm.
        "dias": {
            str(ano): por_ano[ano]["payload"]["dias"]
            for ano in anos
            if "dias" in por_ano[ano]["payload"]
        },
        # A página, e não o ZIP de 90 MB.
        "url": DADOS_HISTORICOS,
    }


def um_registro(
    resumir: Callable[[dict[str, Any]], dict[str, Any]],
) -> Callable[[list[dict[str, Any]]], dict[str, Any]]:
    """Para a fonte de um registro só: o mais novo vale."""
    return lambda linhas: {**resumir(linhas[-1]["payload"]), "url": linhas[-1]["url"]}


PREPARAR: dict[str, Callable[[list[dict[str, Any]]], dict[str, Any]]] = {
    "assassinatos": um_registro(crimes),
    "roubos": um_registro(crimes),
    "reservatorios": um_registro(reservatorios),
    "calor": calor,
}


def preparar(linhas: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    por_indicador = defaultdict(list)
    for linha in linhas:
        if (indicador := linha["payload"].get("indicador")) in PREPARAR:
            por_indicador[indicador].append(linha)
    return {
        indicador: PREPARAR[indicador](do_indicador)
        for indicador, do_indicador in por_indicador.items()
    }
