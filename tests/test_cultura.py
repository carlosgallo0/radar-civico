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
        ("evento", "cultural", "Réveillon Happiness 2027", "festas"),
        ("festival", "musica", "Qualquer", "musica"),
        ("apresentacao-artistica", "cultural", "Samba no quintal", "musica"),
        ("apresentacao-artistica", "danca", "O Quebra-Nozes", "teatro"),
        ("exibicao", "audiovisual", "Curtas", "cinema"),
        ("exibicao", "comedia", "Corrida das Blogueiras", "teatro"),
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
        ("Centro Cultural Unimed BH Minas", "Centro Cultural Unimed-BH Minas"),
        ("Funarte MG – Galpão 3 – Rua Januária, 68 – Centro", "Funarte MG"),
        ("Porks Castelo — Rua Castelo de Alenquer, 50 - Castelo", "Porks Castelo"),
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


@pytest.mark.parametrize(
    ("mudancas", "trocou"),
    [
        ({}, True),
        ({"hora": "21:00"}, False),
        ({"hora": None}, False),
        ({"inicio": "2026-12-14", "fim": "2026-12-14"}, False),
        ({"local": "Teatro Marília"}, False),
        ({"titulo": "Espetáculo: Outra Coisa"}, False),
    ],
)
def test_pagina_refeita_nao_e_cancelamento(mudancas, trocou):
    nova = {
        "titulo": "Espetáculo: Pergunte Alguma Coisa – Fulana e Beltrana",
        "local": "Teatro Sesiminas – Rua Padre Marinho, 60 – Santa Efigênia",
    }
    linhas = [
        evento(
            titulo="Espetáculo: Pergunte Alguma Coisa",
            local="Centro Cultural Sesiminas - Rua Padre Marinho, 60 - Santa Efigênia",
            sumiu=True,
        ),
        evento(**{**nova, **mudancas}),
    ]
    avisos = [e["atencao"] for e in cultura.preparar_eventos(linhas, HOJE)]
    assert sorted(avisos) == ([False] if trocou else [False, True])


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


def test_temporada_que_a_casa_e_a_cidade_trazem():
    comum = {"local": "Centro Cultural Banco do Brasil - CCBB", "fim": "2027-02-01"}
    cidade = evento(
        titulo="Teatro para bebês: Para Ninar o Mundo", inicio=None, hora="10:00", gratis=True,
        **comum,
    )  # fmt: skip
    casa = evento(
        titulo="Para Ninar o Mundo – teatro para bebês", inicio="2026-12-06", hora="11:00",
        dias=[0, 6], **comum,
    )  # fmt: skip
    prontos = [cultura.preparar_eventos([linha], HOJE) for linha in (cidade, casa)]
    [junto] = cultura.juntar_casas(*prontos)
    assert junto["titulo"] == "Teatro para bebês: Para Ninar o Mundo"
    assert (junto["inicio"], junto["hora"], junto["dias"]) == ("2026-12-06", "11:00", [0, 6])
    assert not junto["gratis"]

    outra = cultura.preparar_eventos([evento(titulo="Outra peça", inicio=None, **comum)], HOJE)
    assert len(cultura.juntar_casas(outra, prontos[1])) == 2


def preparado(**mudancas):
    return {
        "titulo": "Peça", "categoria": "teatro", "inicio": "2026-12-10", "fim": "2026-12-10",
        "hora": "20:00", "casa": "CCBB", **mudancas,
    }  # fmt: skip


@pytest.mark.parametrize(
    ("mudancas", "secao"),
    [
        ({}, "dia"),
        ({"fim": "2026-12-16"}, "dia"),
        ({"fim": "2026-12-17"}, "cartaz"),
        ({"inicio": "2026-12-11", "fim": "2026-12-21"}, "dia"),  # ainda não estreou
        ({"inicio": None, "fim": "2026-12-12"}, "cartaz"),
        ({"inicio": None, "fim": None}, "cartaz"),
        ({"categoria": "cinema", "fim": "2026-12-30"}, "cinema"),
        ({"categoria": "cinema", "titulo": "Programação Dezembro 2026"}, "cinema"),
        ({"titulo": "Programação de Dezembro - Centro Cultural X"}, "programacao"),
        ({"titulo": "Programação educativa de dezembro"}, "programacao"),
        ({"titulo": "Lançamento da programação"}, "dia"),
        ({"titulo": "Ensaio Batuque de Saia", "categoria": "festas"}, "carnaval"),
        ({"titulo": "Ensaio Blocokebrae", "categoria": "festas"}, "carnaval"),
        ({"titulo": "Ensaio aberto do quarteto", "categoria": "musica"}, "dia"),
    ],
)
def test_secao(mudancas, secao):
    assert cultura.secao(preparado(**mudancas), HOJE) == secao


def test_programacao_do_mes_leva_o_nome_da_casa():
    mes = {"inicio": None, "fim": "2026-12-31"}
    eventos = [
        preparado(titulo="Programação Dezembro 2026 - Centro Cultural X", casa="Rua Y", **mes),
        preparado(titulo="Biblioteca Z - Programação de Dezembro - 2026", casa="Rua W", **mes),
        preparado(titulo="Programação educativa de dezembro", casa="Palácio das Artes", **mes),
    ]
    prontos = cultura.organizar(eventos, HOJE)
    assert [(e["titulo"], e["casa"], e["grupo"]) for e in prontos] == [
        ("Centro Cultural X", "Centro Cultural X", "centros"),
        ("Biblioteca Z", "Biblioteca Z", "museus"),
        ("Programação educativa de dezembro", "Palácio das Artes", "teatros"),
    ]


def test_programacao_do_cinema_some_quando_ha_sessoes():
    cine = {"categoria": "cinema", "casa": "Cine Santa Tereza"}
    mes = preparado(titulo="Cine Santa Tereza - Programação Dezembro 2026", **cine)
    assert len(cultura.organizar([mes], HOJE)) == 1
    prontos = cultura.organizar([mes, preparado(titulo="Kevin", **cine)], HOJE)
    assert [e["titulo"] for e in prontos] == ["Kevin"]


@pytest.mark.parametrize(
    ("casa", "grupo"),
    [
        ("Cine Santa Tereza", "cinemas"),
        ("Cine Theatro Brasil", "teatros"),
        ("Palácio das Artes", "teatros"),
        ("Parque do Palácio", "rua"),
        ("Museu e Bar Clube da Esquina", "museus"),
        ("Centro Cultural UFMG", "centros"),
        ("Clube de Jazz", "shows"),
        ("Edifício Maletta", "outros"),
        (None, "outros"),
    ],
)
def test_grupo_do_lugar(casa, grupo):
    assert cultura.grupo_do_lugar(casa) == grupo


def test_dia_em_que_comecou_vem_do_que_a_agenda_dizia_antes():
    linha = evento(titulo="Orquestra", inicio=None, fim="2026-12-12")
    [e] = cultura.preparar_eventos([{**linha, "comecou": "2026-12-09"}], HOJE)
    assert e["inicio"] == "2026-12-09"
    assert cultura.secao(e, HOJE) == "dia"
    [e] = cultura.preparar_eventos([{**linha, "comecou": "2026-12-11"}], HOJE)
    assert e["inicio"] is None


@pytest.mark.parametrize(
    ("titulo", "inicio", "fim", "hora", "acaba"),
    [
        # A festa da virada é do dia 31, mesmo com a data de fim errada.
        ("Réveillon 2027", "2026-12-31", "2027-12-01", None, "2026-12-31"),
        ("Porks Castelo", "2026-12-31", "2027-01-01", "21:00", "2026-12-31"),
        ("Réveillon na serra", "2026-12-30", "2027-01-02", None, "2026-12-31"),
        # De dia, ou em outra data, os dois dias valem.
        ("Feira da Praça", "2026-12-31", "2027-01-01", "10:00", "2027-01-01"),
        ("Show Mortification", "2027-02-19", "2027-02-20", "18:30", "2027-02-20"),
    ],
)
def test_a_festa_da_virada_e_so_do_dia_31(titulo, inicio, fim, hora, acaba):
    [e] = cultura.preparar_eventos([evento(titulo=titulo, inicio=inicio, fim=fim, hora=hora)], HOJE)
    assert e["fim"] == acaba


def test_mesmo_evento_com_as_palavras_em_outra_ordem():
    linhas = [
        evento(titulo="Corrida das Blogueiras - Turnê 8"),
        evento(titulo="Turnê: Corrida das Blogueiras 8"),
    ]
    assert len(cultura.preparar_eventos(linhas, HOJE)) == 1


def test_eventos_a_mao_no_formato_da_agenda_e_sem_os_que_passaram(tmp_path):
    arquivo = tmp_path / "agenda.yaml"
    arquivo.write_text(
        """
eventos:
  - titulo: "Forró na Praça: Trio Classe A"
    data: 2026-12-21
    hora: "18:00"
    casa: Forno da Saudade
    categoria: musica
    url: https://www.instagram.com/fornodasaudade/
  - titulo: Já passou
    data: 2026-12-01
    casa: Forno da Saudade
    categoria: musica
    url: https://x.example/velho
""",
        encoding="utf-8",
    )
    eventos = cultura.eventos_a_mao(cultura.ler_a_mao(arquivo), HOJE)
    assert [e["titulo"] for e in eventos] == ["Forró na Praça: Trio Classe A"]
    e = eventos[0]
    assert (e["inicio"], e["fim"], e["hora"], e["casa"]) == (
        "2026-12-21",
        "2026-12-21",
        "18:00",
        "Forno da Saudade",
    )
    assert e["gratis"] is False and e["dias"] == [] and e["foto"] is None
    assert cultura.organizar(eventos, HOJE)[0]["secao"] == "dia"


def test_evento_a_mao_cede_lugar_ao_da_agenda():
    a_mao = cultura.eventos_a_mao(
        [
            {
                "titulo": "Forró na Praça",
                "data": "2026-12-21",
                "hora": "18:00",
                "casa": "Forno da Saudade",
                "categoria": "musica",
                "url": "https://x.example/insta",
            }
        ],
        HOJE,
    )
    da_agenda = [
        {
            **a_mao[0],
            "titulo": "Forró na Praça com Trio Classe A",
            "url": "https://x.example/agenda",
        }
    ]
    juntos = cultura.juntar_casas(da_agenda, a_mao)
    assert [e["url"] for e in juntos] == ["https://x.example/agenda"]


def test_o_arquivo_de_verdade_se_le():
    for e in cultura.ler_a_mao():
        assert {"titulo", "data", "casa", "categoria", "url"} <= e.keys()
        assert e["categoria"] in {"musica", "teatro", "cinema", "exposicoes", "festas", "encontros"}


@pytest.mark.parametrize(
    ("descricao", "gratis"),
    [
        ("Beethoven, Brahms e Brasil • Entrada gratuita • Música de câmara", True),
        ("Programação de Ensaios (Entrada Franca)", True),
        ("O show é gratuito e aberto ao público.", True),
        ("Entrada gratuita para crianças até 5 anos", False),
        ("Jazz e Vinhos (Rolha Free)", False),
        (None, False),
    ],
)
def test_gratis_pelo_texto_da_casa(descricao, gratis):
    [e] = cultura.preparar_eventos([evento(descricao=descricao)], HOJE)
    assert e["gratis"] is gratis
