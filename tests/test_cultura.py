from datetime import date

import pytest

from pipeline import cultura

HOJE = date(2026, 12, 10)


def evento(sumiu=False, **mudancas):
    payload = {
        "titulo": "Show: Alaíde Costa", "descricao": None, "inicio": "2026-12-13",
        "fim": "2026-12-13", "hora": "19:00", "local": "Palácio das Artes", "formato": "show",
        "tipo": "musica", "gratis": False, **mudancas,
    }  # fmt: skip
    return {"url": f"https://x.example/{payload['titulo']}", "payload": payload, "sumiu": sumiu}


def filme(titulo="Duna", semana="2026-12-10", estreia=None, genero="Fantasia | Ação"):
    payload = {
        "titulo": titulo, "genero": genero, "classificacao": "14",
        "estreia": estreia, "semana": semana,
    }  # fmt: skip
    return {"url": f"https://x.example/{titulo}", "payload": payload, "sumiu": False}


@pytest.mark.parametrize(
    ("formato", "tipo", "titulo", "esperada"),
    [
        ("show", "musica", "Qualquer", "musica"),
        ("exposicao", "musica", "Qualquer", "exposicoes"),
        ("festa", "musica", "Réveillon", "festas"),
        ("festival", "musica", "Qualquer", "musica"),
        ("apresentacao-artistica", "cultural", "Samba no quintal", "musica"),
        ("apresentacao-artistica", "danca", "O Quebra-Nozes", "teatro"),
        ("", "", "Qualquer", "encontros"),
    ],
)
def test_categoria(formato, tipo, titulo, esperada):
    assert cultura.categoria(formato, tipo, titulo) == esperada


@pytest.mark.parametrize(
    ("local", "esperada"),
    [
        ("Grande Teatro Cemig - Av. Afonso Pena, 1537", "Palácio das Artes"),
        ("Centro Cultural Banco do Brasil - Teatro II\nPraça da Liberdade", "CCBB"),
        ("Museu Inimá de Paula\nRua da Bahia, 1201 - Centro", "Museu Inimá de Paula"),
        ("Minascentro - Avenida Augusto de Lima, 785", "Minascentro"),
        ("", None),
    ],
)
def test_casa(local, esperada):
    assert cultura.casa(local) == esperada


def test_casa_pelo_titulo():
    titulo = "Programação Dezembro 2026 - Teatro Marília"
    assert cultura.casa("Av. Professor Alfredo Balena, 586", titulo) == "Teatro Marília"


def test_eventos_sem_os_que_acabaram_nem_os_repetidos():
    linhas = [
        evento(titulo="Acabou", inicio="2026-12-01", fim="2026-12-09"),
        evento(),
        evento(titulo="Alaíde Costa!", fim="2026-12-14"),
        evento(titulo="Em andamento", inicio=None, fim="2026-12-10"),
    ]
    prontos = cultura.preparar_eventos(linhas, HOJE)
    assert [(e["titulo"], e["fim"]) for e in prontos] == [
        ("Em andamento", "2026-12-10"),
        ("Alaíde Costa!", "2026-12-14"),
    ]


def test_filmes_so_da_ultima_semana():
    linhas = [
        filme("Saiu", semana="2026-12-03"),
        filme("Vem aí", estreia="2026-12-17"),
        filme("Já estreou", estreia="2026-12-03"),
    ]
    prontos = cultura.preparar_filmes(linhas, HOJE)
    assert [(f["titulo"], f["estreia"]) for f in prontos] == [
        ("Já estreou", None),
        ("Vem aí", "2026-12-17"),
    ]
    assert prontos[0]["genero"] == "Fantasia, Ação"


def test_filmes_velhos_demais_somem():
    assert cultura.preparar_filmes([filme(semana="2026-11-19")], HOJE) == []
    assert cultura.preparar_filmes([], HOJE) == []


def test_palacio_so_acrescenta_o_que_falta():
    agenda = cultura.preparar_eventos([evento(titulo="Show: Alaíde Costa - Meu vício")], HOJE)
    linhas = [
        {"url": f"https://p.example/{i}", "payload": dict(titulo=t, categorias=c, visto=v)}
        for i, (t, c, v) in enumerate(
            [
                ("Alaide Costa: Meu vício", ["musica"], "2026-12-10"),
                ("24º MUMIA", ["outros", "cinema"], "2026-12-10"),
                ("Já saiu", ["musica"], "2026-12-09"),
            ]
        )
    ]
    juntos = cultura.juntar_palacio(agenda, linhas, HOJE)
    assert [(e["titulo"], e["categoria"], e["fim"]) for e in juntos] == [
        ("24º MUMIA", "cinema", None),
        ("Alaíde Costa - Meu vício", "musica", "2026-12-13"),
    ]
    assert cultura.juntar_palacio(agenda, linhas, date(2027, 1, 10)) == agenda


def test_aviso_de_evento_que_pode_ter_sido_cancelado():
    linhas = [
        evento(titulo="A", sumiu=True),
        evento(titulo="B"),
        evento(titulo="C (CANCELADO)"),
        evento(titulo="Mudou de página", sumiu=True, fim="2026-12-20"),
        evento(titulo="Mudou de pagina!"),
    ]
    prontos = cultura.preparar_eventos(linhas, HOJE)
    assert {e["titulo"]: e["atencao"] for e in prontos} == {
        "A": True,
        "B": False,
        "C (CANCELADO)": True,
        "Mudou de pagina!": False,
    }


def test_filmes_dos_cinemas_independentes():
    rede = cultura.preparar_filmes(
        [filme("Behemoth! Uma vida composta"), filme("Shrek (25º Aniversário)"), filme("Duna")],
        HOJE,
    )
    belas = cultura.preparar_filmes([filme("Behemoth"), filme("Leviticus")], HOJE)
    minas = cultura.preparar_filmes([filme("Shrek (Relançamento)"), filme("Leviticus")], HOJE)
    juntos = cultura.juntar_filmes(rede, {"Belas": belas, "Minas": minas})
    assert {f["titulo"]: f["casas"] for f in juntos} == {
        "Behemoth! Uma vida composta": ["Belas"],
        "Duna": [],
        "Leviticus": ["Belas", "Minas"],
        "Shrek (25º Aniversário)": ["Minas"],
    }


@pytest.mark.parametrize(
    ("mudancas", "repetido"),
    [
        ({"titulo": "Alaíde Costa canta Johnny Alf", "hora": "21:00"}, True),
        ({"titulo": "Outro nome para o mesmo show"}, True),
        ({"titulo": "Segunda sessão da noite", "hora": "21:00"}, False),
        ({"local": "Clube de Jazz do Café com Letras"}, False),
        ({"inicio": "2026-12-14", "fim": "2026-12-14"}, False),
    ],
)
def test_juntar_casas_sem_repetir(mudancas, repetido):
    cidade = cultura.preparar_eventos([evento()], HOJE)
    da_casa = cultura.preparar_eventos([evento(**mudancas)], HOJE)
    assert len(cultura.juntar_casas(cidade, da_casa)) == (1 if repetido else 2)
