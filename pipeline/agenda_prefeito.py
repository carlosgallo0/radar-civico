"""Agenda do prefeito: do que o conector leu aos dias que o site mostra."""

from datetime import date, datetime, timedelta, timezone
from typing import Any

BRASILIA = timezone(timedelta(hours=-3))
DIAS = 7


def preparar(linhas: list[dict[str, Any]], hoje: date) -> dict[str, Any] | None:
    """Hoje e os próximos dias que têm compromisso, cada um em ordem de horário."""
    if not linhas:
        return None
    linha = max(linhas, key=lambda x: x["payload"]["lido_em"])
    dados = linha["payload"]
    por_dia: dict[date, list[dict[str, Any]]] = {}
    for c in dados["compromissos"]:
        for dia, compromisso in _por_dia(c):
            if hoje <= dia < hoje + timedelta(days=DIAS):
                por_dia.setdefault(dia, []).append(compromisso)
    return {
        "prefeito": dados["prefeito"],
        "lido_em": dados["lido_em"],
        "url": linha["url"],
        "dias": [
            {
                "dia": dia.isoformat(),
                # O dia todo vem antes; depois, por horário.
                "compromissos": sorted(por_dia[dia], key=lambda c: c["hora"] or ""),
            }
            for dia in sorted(por_dia)
        ],
    }


def _por_dia(c: dict[str, Any]) -> list[tuple[date, dict[str, Any]]]:
    base = {"titulo": c["titulo"], "local": c["local"]}
    if c["dia_todo"]:
        # No Google, o fim de quem dura o dia todo é o dia seguinte ao último.
        inicio, fim = date.fromisoformat(c["inicio"]), date.fromisoformat(c["fim"])
        dias = [inicio + timedelta(days=n) for n in range(max((fim - inicio).days, 1))]
        return [(d, {**base, "hora": None, "fim": None}) for d in dias]
    inicio = datetime.fromisoformat(c["inicio"]).astimezone(BRASILIA)
    fim = datetime.fromisoformat(c["fim"]).astimezone(BRASILIA)
    return [
        (
            inicio.date(),
            {
                **base,
                "hora": inicio.strftime("%H:%M"),
                "fim": fim.strftime("%H:%M") if fim.date() == inicio.date() else None,
            },
        )
    ]
