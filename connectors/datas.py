"""Datas escritas por extenso, como em "dias 12 e 13 de dezembro, às 20h"."""

import re
from datetime import date, timedelta

MESES = {
    nome: numero
    for numero, nome in enumerate(
        "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro "
        "dezembro".split(),
        start=1,
    )
}
_DATA = re.compile(
    r"((?:\d{1,2}º?(?:\s*,\s*|\s+(?:e|a|até)\s+))*\d{1,2})º?\s+de\s+"
    rf"({'|'.join(MESES)})\b(?:\s+de\s+(\d{{4}}))?(?!\s+do ano passado)",
    re.IGNORECASE,
)
_HORA = re.compile(r"(?:às|as)\s*(\d{1,2})\s?[h:](\d{2})?", re.IGNORECASE)


def proximas_datas(
    texto: str, hoje: date, alcance: timedelta = timedelta(days=60)
) -> tuple[date, date, str | None] | None:
    """Primeiro dia, último dia e hora do primeiro, entre hoje e o alcance.

    O que já passou ou está longe demais costuma ser história, não programação: fica de fora.
    """
    achadas: list[tuple[date, str | None]] = []
    for achado in _DATA.finditer(texto):
        dias, mes, ano = achado.groups()
        hora = _hora(texto[achado.end() : achado.end() + 40])
        for dia in re.findall(r"\d+", dias):
            data = completar_data(int(dia), MESES[mes.lower()], int(ano) if ano else None, hoje)
            if data and hoje <= data <= hoje + alcance:
                achadas.append((data, hora))
    if not achadas:
        return None
    primeira = min(data for data, _ in achadas)
    horas = [hora for data, hora in achadas if data == primeira and hora]
    return primeira, max(data for data, _ in achadas), horas[0] if horas else None


def completar_data(dia: int, mes: int, ano: int | None, hoje: date) -> date | None:
    """Descobre o ano quando a fonte só diz o dia e o mês."""
    try:
        if ano:
            return date(ano, mes, dia)
        data = date(hoje.year, mes, dia)
        # Em dezembro, "10 de janeiro" é o do ano que vem.
        return date(hoje.year + 1, mes, dia) if data < hoje - timedelta(days=180) else data
    except ValueError:
        return None


def _hora(texto: str) -> str | None:
    achado = _HORA.search(texto)
    return f"{int(achado[1]):02d}:{achado[2] or '00'}" if achado else None
