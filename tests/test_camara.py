from datetime import date

import pytest

from connectors import cmbh_comissoes, cmbh_vereadores
from connectors.cmbh_plenario import paragrafos_do_docx
from pipeline import camara

HOJE = date(2026, 12, 26)
LJ = "https://www.cmbh.mg.gov.br/atividade-legislativa/comissoes/legislacao-e-justica"
SAUDE = "https://www.cmbh.mg.gov.br/atividade-legislativa/comissoes/saude-e-saneamento"


@pytest.fixture
def linhas(fixture):
    """O que o banco teria depois de uma coleta das duas fontes, com duas comissões lidas."""
    texto = lambda nome: fixture(nome).decode("utf-8")  # noqa: E731
    vereadores = cmbh_vereadores.ler_lista(texto("cmbh_vereadores/lista.html"))
    cmbh_vereadores.juntar_blocos(
        vereadores, cmbh_vereadores.ler_blocos(texto("cmbh_vereadores/blocos.html"))
    )
    lista = cmbh_comissoes.ler_lista(texto("cmbh_comissoes/comissoes.html"))
    comissoes = [{"url": cmbh_comissoes.LISTA, "payload": {"registro": "lista", **lista}}]
    for nome, url in (("legislacao", LJ), ("saude", SAUDE)):
        resumo = next(c for c in lista["permanentes"] if c["url"] == url)
        pagina = cmbh_comissoes.ler_comissao(texto(f"cmbh_comissoes/{nome}.html"))
        comissoes.append({"url": url, "payload": {"registro": "comissao", **resumo, **pagina}})
    pauta = cmbh_comissoes.ler_pauta(
        paragrafos_do_docx(fixture("cmbh_comissoes/resultado_legislacao_44.docx"))
    )
    comissoes.append(
        {
            "url": "https://www.cmbh.mg.gov.br/atividade-legislativa/pesquisar-reunioes/lj44",
            "payload": {
                "registro": "reuniao",
                "comissao": "Legislação e Justiça",
                "comissao_url": LJ,
                "dia": "2026-12-22",
                "titulo": "44ª Reunião Ordinária",
                "finalidade": None,
                "documento": "resultado",
                **pauta,
            },
        }
    )
    lei = {
        "url": "https://www.cmbh.mg.gov.br/leis/1",
        "fonte": "cmbh",
        "payload": {
            "sigla": "LEI",
            "numero": "11900",
            "ano": "2026",
            "ementa": "Institui a semana da pessoa idosa.",
            "data": "2026-12-10",
            "autores": [{"nome": "Arruda", "partido": None, "parlamentar": True}],
            "situacao": "Virou lei",
        },
    }
    return {
        "vereadores": [
            {
                "url": cmbh_vereadores.LISTA,
                "payload": {"lido_em": "2026-12-26", "vereadores": vereadores},
            }
        ],
        "comissoes": comissoes,
        "leis": [lei],
    }


def preparado(linhas):
    return camara.preparar(linhas["vereadores"], linhas["comissoes"], linhas["leis"], HOJE)


def test_so_as_comissoes_com_pagina_ganham_cartao(linhas):
    dados = preparado(linhas)
    assert [c["nome"] for c in dados["comissoes"]] == ["Legislação e Justiça", "Saúde e Saneamento"]
    # As da lista sem página lida vão só com o nome, como as temporárias de emenda e veto.
    outras = {c["nome"] for c in dados["outras_comissoes"]}
    assert "Requerimento 1006/2026 - CPI - Educação" in outras
    assert "Mulheres" in outras


def test_cartao_da_comissao(linhas):
    lj = preparado(linhas)["comissoes"][0]
    assert lj["id"] == "legislacao-e-justica"
    assert lj["tipo"] == "Permanente"
    assert lj["membros"][0] == {
        "nome": "Uner Augusto",
        "cargo": "Presidente",
        "suplente": False,
        "id": "uner-augusto",
    }
    assert lj["pauta"]["titulo"] == "44ª Reunião Ordinária"
    primeiro = lj["pauta"]["itens"][0]
    assert primeiro["rotulo"] == "Projeto de lei 41/2025"
    assert primeiro["selo"] == "PL"
    assert primeiro["autores"] == ["Flávia Borja"]
    # Das reuniões de 26/11 para cá, 3 ordinárias.
    assert lj["no_mes"] == {"reunioes": 3, "visitas": 0, "audiencias": 0}


def test_o_que_cada_vereador_assina_e_relata(linhas):
    pessoas = {p["nome"]: p for p in preparado(linhas)["vereadores"]}
    assert len(pessoas) == 41
    nenem = pessoas["Neném da Farmácia"]
    assert nenem["conta"]["projetos"] == 3  # PL 964, 965 e 986/2026
    assert nenem["recentes"][0]["onde"] == "Legislação e Justiça"
    assert {c["nome"] for c in nenem["comissoes"]} == {"Saúde e Saneamento"}
    fernanda = pessoas["Fernanda Pereira Altoé"]
    assert fernanda["conta"]["relatorias"] > 5
    assert fernanda["comissoes"] == [
        {
            "id": "legislacao-e-justica",
            "nome": "Legislação e Justiça",
            "tipo": "Permanente",
            "cargo": None,
            "suplente": False,
        }
    ]
    # A lei do plenário conta como lei, não como projeto.
    arruda = pessoas["Arruda"]
    assert arruda["conta"]["leis"] == 1
    assert arruda["recentes"][-1]["rotulo"] == "Lei 11.900/2026"
    assert arruda["credito"] == "Câmara Municipal de Belo Horizonte"


def test_resumo(linhas):
    resumo = preparado(linhas)["resumo"]
    assert resumo["permanentes"] == 2
    assert resumo["partidos"][0] == {"sigla": "PL", "n": 7}


def test_sem_nada_coletado_sai_vazio():
    dados = camara.preparar([], [], [], HOJE)
    assert dados["comissoes"] == []
    assert dados["vereadores"] == []
    assert dados["pautas_desde"] is None


def test_partido_completa_a_autoria():
    partidos = {"iza lourenca": "PSOL"}
    autores = [
        {"nome": "Iza Lourença", "partido": None, "parlamentar": True},
        {"nome": "Prefeitura", "partido": None, "parlamentar": False},
    ]
    assert camara.com_partido(autores, partidos)[0]["partido"] == "PSOL"
    assert camara.com_partido(autores, partidos)[1]["partido"] is None


@pytest.mark.parametrize(
    ("nome", "tipo", "curto"),
    [
        ("Requerimento 1006/2026 - CPI - Educação", "cpi", "CPI: Educação"),
        (
            "Requerimento 186/2025 - Gastronomia, Moda e Turismo em BH",
            "estudo",
            "Estudo: Gastronomia, Moda e Turismo em BH",
        ),
        ("Saúde e Saneamento", "permanente", "Saúde e Saneamento"),
    ],
)
def test_nome_curto_das_temporarias(nome, tipo, curto):
    assert camara.nome_curto(nome, tipo) == curto
