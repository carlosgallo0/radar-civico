from datetime import date

import pytest

from connectors.datas import dia_mais_perto, dias_da_semana, proximas_datas

HOJE = date(2026, 12, 10)


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        (
            "Estreia 11 de dezembro – sexta, às 20h | Temporada: 12 e 13 de dezembro – sábado, "
            "às 20h, e domingo, às 17h30 15 e 16 de dezembro às 20h 18 a 20 de dezembro",
            (date(2026, 12, 11), date(2026, 12, 20), "20:00"),
        ),
        (
            "nos dias 19 de dezembro, às 19h30; e 20 de dezembro, às 18h",
            (date(2026, 12, 19), date(2026, 12, 20), "19:30"),
        ),
        ("No dia 23 de janeiro de 2027 (sábado)", (date(2027, 1, 23), date(2027, 1, 23), None)),
        ("10 de janeiro", (date(2027, 1, 10), date(2027, 1, 10), None)),
        ("Aos 90 anos, feitos em 15 de dezembro do ano passado", None),
        ("Em 15 de outubro de 1978, o cinema abriu", None),
        ("volta em 13 de março de 2027", None),
        ("31 de fevereiro", None),
        ("sem data nenhuma", None),
    ],
)
def test_proximas_datas(texto, esperado):
    assert proximas_datas(texto, HOJE) == esperado


@pytest.mark.parametrize(
    ("texto", "dias"),
    [
        ("O espetáculo acontece no Teatro I, de quinta a segunda, às 20h.", [0, 1, 4, 5, 6]),
        ("De sexta-feira a domingo, sempre às 19h", [0, 5, 6]),
        ("Sextas e sábados, às 20h, e domingos, às 18h", [0, 5, 6]),
        ("Todas as terças", [2]),
        ("De terça a domingo, exceto quinta", []),
        ("sábado, 12/12, às 19h", []),
        ("sábado, 12 de dezembro", []),
        ("Às 20h", []),
    ],
)
def test_dias_da_semana(texto, dias):
    assert dias_da_semana(texto) == dias


@pytest.mark.parametrize(
    ("dia", "mes", "semana", "esperado"),
    [
        (5, "janeiro", "terça", date(2027, 1, 5)),
        (29, "dezembro", "terça-feira", date(2026, 12, 29)),
        (31, "domingo", "quinta", date(2026, 12, 31)),
        (5, "janeiro", "quinta", None),  # o dia da semana não bate
    ],
)
def test_dia_mais_perto(dia, mes, semana, esperado):
    assert dia_mais_perto(dia, mes, semana, date(2026, 12, 30)) == esperado
