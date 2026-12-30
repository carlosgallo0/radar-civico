import copy
from datetime import UTC, datetime

import pytest
from psycopg.rows import dict_row

from connectors.base import RawItem
from connectors.cmbh_vereadores import chave, juntar_blocos, ler_blocos, ler_lista
from pipeline import banco, composicao, exportar, fontes
from pipeline.eleitos import escolher, somar_votos


@pytest.fixture(scope="module")
def partidos():
    return composicao.Partidos.carregar()


@pytest.fixture(scope="module")
def eleitos():
    return composicao.carregar_eleitos()


@pytest.fixture
def hoje(fixture):
    """Os 41 de hoje, como o conector lê as duas páginas da Câmara."""
    pagina = lambda nome: fixture(f"cmbh_vereadores/{nome}").decode("utf-8")  # noqa: E731
    vereadores = ler_lista(pagina("lista.html"))
    juntar_blocos(vereadores, ler_blocos(pagina("blocos.html")))
    return vereadores


def montar(retratos, eleitos, partidos):
    return composicao.montar(retratos, eleitos, partidos, composicao.carregar_ajustes())


def retrato(dia, vereadores):
    return {"lido_em": dia, "vereadores": vereadores}


def de(slug, linhas):
    return [
        {k: v for k, v in linha.items() if k != "slug"} for linha in linhas if linha["slug"] == slug
    ]


# Partidos --------------------------------------------------------------------------------------


def _luminancia(cor):
    canais = [int(cor[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in canais]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contraste(a, b):
    claro, escuro = sorted((_luminancia(a), _luminancia(b)), reverse=True)
    return (claro + 0.05) / (escuro + 0.05)


def test_texto_legivel_em_cima_de_cada_cor(partidos):
    for p in [*partidos.lista, {"sigla": "sem", **partidos.sem_partido}]:
        assert contraste(p["cor"], p["cor_texto"]) >= 4.5, p["sigla"]


def test_cada_partido_com_sigla_numero_e_cor_proprios(partidos):
    for campo in ("sigla", "numero", "cor"):
        valores = [p[campo] for p in partidos.lista]
        assert len(valores) == len(set(valores)), campo


def test_sigla_como_o_tse_e_a_camara_escrevem(partidos):
    assert partidos.sigla("PODE") == "Podemos"
    assert partidos.sigla("PC do B") == partidos.sigla("PCdoB") == "PCdoB"
    assert partidos.sigla("UNIÃO") == "União"
    assert partidos.sigla("REPUBLICANOS") == "Republicanos"
    assert partidos.sigla("Partido Pirata") is None
    assert partidos.sigla(None) is None


def test_todo_partido_da_camara_e_da_eleicao_tem_cor(partidos, eleitos, hoje):
    for escrita in {v["partido"] for v in hoje} | {c["partido"] for c in eleitos}:
        assert partidos.sigla(escrita), escrita


# Eleição ---------------------------------------------------------------------------------------


def test_numeros_de_controle_da_eleicao(eleitos):
    """docs/modulo_camara_votos.md, seção 5.3."""
    votos = {c["nome_urna"]: c["votos"] for c in eleitos}
    assert sum(c["situacao"] == "eleito" for c in eleitos) == 41
    assert votos["PABLO ALMEIDA"] == 39_960
    assert votos["PROFESSORA MARLI"] == 23_773
    assert votos["IZA LOURENÇA"] == 21_485


def _linha(sq, nome, partido, situacao, federacao="", **resto):
    return {
        "SG_UE": "41238",
        "CD_MUNICIPIO": "41238",
        "DS_CARGO": "Vereador",
        "NR_TURNO": "1",
        "SQ_CANDIDATO": sq,
        "NM_URNA_CANDIDATO": nome,
        "NR_CANDIDATO": "10000",
        "SG_PARTIDO": partido,
        "NR_FEDERACAO": "1" if federacao else "-1",
        "SG_FEDERACAO": federacao,
        "DS_SIT_TOT_TURNO": situacao,
        "DS_GENERO": "FEMININO",
        **resto,
    }


def test_suplentes_em_ordem_de_votos_dentro_da_lista(partidos, monkeypatch):
    monkeypatch.setattr("pipeline.eleitos.CADEIRAS", 2)
    candidatos = [
        _linha("1", "A", "PSOL", "ELEITO POR QP", "FED"),
        _linha("2", "B", "REDE", "SUPLENTE", "FED"),
        _linha("3", "C", "PSOL", "SUPLENTE", "FED"),
        _linha("4", "D", "PT", "ELEITO POR MÉDIA"),
        _linha("5", "E", "PL", "SUPLENTE"),  # o PL não elegeu ninguém aqui
        _linha("6", "F", "PT", "NÃO ELEITO"),
        {**_linha("7", "G", "PT", "ELEITO POR QP"), "SG_UE": "12345"},  # outra cidade
    ]
    votos = somar_votos(
        [
            {**_linha("2", "B", "REDE", ""), "QT_VOTOS_NOMINAIS_VALIDOS": "50"},
            {**_linha("2", "B", "REDE", ""), "QT_VOTOS_NOMINAIS_VALIDOS": "30", "NR_ZONA": "2"},
            {**_linha("3", "C", "PSOL", ""), "QT_VOTOS_NOMINAIS_VALIDOS": "70"},
        ]
    )
    lista = escolher(candidatos, votos, partidos)
    assert [(c["nome_urna"], c["situacao"], c.get("suplencia")) for c in lista] == [
        ("A", "eleito", None),
        ("D", "eleito", None),
        ("B", "suplente", 1),  # 80 votos, somadas as zonas
        ("C", "suplente", 2),
    ]
    assert lista[2]["partido"] == "Rede"


def test_eleitos_que_nao_fecham_as_cadeiras_e_erro(partidos):
    with pytest.raises(ValueError):
        escolher([_linha("1", "A", "PT", "ELEITO POR QP")], {}, partidos)


# Composição ------------------------------------------------------------------------------------


def test_hoje_cada_vereador_tem_par_no_tse(hoje, eleitos):
    """Se falhar: um suplente novo assumiu, ou o nome parlamentar mudou. Ajustar em
    docs/composicao_ajustes.yaml, ou refazer docs/eleitos_cmbh_2024.yaml com mais suplentes."""
    nomes = {chave(c["nome_urna"]) for c in eleitos}
    nomes |= {chave(p) for p in composicao.carregar_ajustes()["nomes"]}
    assert [v["nome"] for v in hoje if chave(v["nome"]) not in nomes] == []


def test_composicao_de_hoje(hoje, eleitos, partidos):
    montado = montar([retrato("2026-12-26", hoje)], eleitos, partidos)
    site = composicao.para_o_site(montado, eleitos)
    assert len(site["em_exercicio"]) == 41
    assert (site["maioria"], site["dois_tercos"]) == (21, 28)
    # A eleita que já não estava na primeira leitura e a suplente que assumiu no lugar dela.
    assert [(s["id"], s["ate"], s["ate_origem"]) for s in site["saidas"]] == [
        ("cida-falabella", "2026-12-26", "radar")
    ]
    nara = site["em_exercicio"]["professora-nara"]
    assert (nara["condicao"], nara["desde"], nara["desde_origem"]) == (
        "suplente",
        "2026-12-26",
        "radar",
    )
    pablo = site["em_exercicio"]["pablo-almeida"]
    assert (pablo["condicao"], pablo["desde"], pablo["desde_origem"]) == (
        "titular",
        "2025-01-01",
        "posse",
    )
    assert pablo["votos_2024"] == 39_960
    mudaram = sorted(s for s, v in site["em_exercicio"].items() if v["mudou_de_partido"])
    assert mudaram == [
        "cleiton-xavier",
        "flavia-borja",
        "irlan-melo",
        "osvaldo-lopes",
        "wagner-ferreira",
    ]
    assert de("flavia-borja", montado["filiacoes"]) == [
        {
            "partido": "DC",
            "inicio": "2024-10-06",
            "inicio_origem": "tse",
            "fim": "2026-12-26",
            "fim_origem": "radar",
        },
        {
            "partido": "Podemos",
            "inicio": "2026-12-26",
            "inicio_origem": "radar",
            "fim": None,
            "fim_origem": None,
        },
    ]


def test_mudancas_entre_uma_leitura_e_outra(hoje, eleitos, partidos):
    depois = copy.deepcopy(hoje)
    arruda = next(v for v in depois if v["nome"] == "Arruda")
    arruda |= {"partido": "PL", "bloco": None, "liderancas": []}
    saiu = next(v for v in depois if v["nome"] == "Pablo Almeida")
    depois.remove(saiu)
    retratos = [retrato("2027-01-10", depois), retrato("2026-12-26", hoje)]  # fora de ordem
    montado = montar(retratos, eleitos, partidos)

    assert [(f["partido"], f["inicio"], f["fim"]) for f in de("arruda", montado["filiacoes"])] == [
        ("Republicanos", "2024-10-06", "2027-01-10"),
        ("PL", "2027-01-10", None),
    ]
    assert [(b["bloco"], b["inicio"], b["fim"]) for b in de("arruda", montado["blocos"])] == [
        ("BH Merece Mais", "2026-12-26", "2027-01-10")
    ]
    assert [(m["inicio"], m["fim"]) for m in de("pablo-almeida", montado["mandatos"])] == [
        ("2025-01-01", "2027-01-10")
    ]
    # Sair da Câmara não é se desfiliar: o partido segue o último que se viu.
    assert de("pablo-almeida", montado["filiacoes"])[-1]["fim"] is None
    lider = [(t["tipo"], t["fim"]) for t in de("pablo-almeida", montado["liderancas"])]
    assert lider == [("Líder da Bancada PL", "2027-01-10")]


def test_quem_volta_ganha_outro_trecho(hoje, eleitos, partidos):
    sem = [v for v in hoje if v["nome"] != "Iza Lourença"]
    retratos = [
        retrato("2026-12-26", hoje),
        retrato("2027-01-05", sem),
        retrato("2027-02-01", hoje),
    ]
    montado = montar(retratos, eleitos, partidos)
    trechos = [
        (m["inicio"], m["inicio_origem"], m["fim"]) for m in de("iza-lourenca", montado["mandatos"])
    ]
    assert trechos == [("2025-01-01", "posse", "2027-01-05"), ("2027-02-01", "radar", None)]


def test_sem_leitura_nao_ha_composicao(eleitos, partidos):
    montado = montar([], eleitos, partidos)
    assert (
        montado["atores"] == [] and composicao.para_o_site(montado, eleitos)["em_exercicio"] == {}
    )


def test_vereador_do_site_ganha_a_sigla_do_site_e_a_eleicao(hoje, eleitos, partidos):
    montado = montar([retrato("2026-12-26", hoje)], eleitos, partidos)
    bh = composicao.para_o_site(montado, eleitos)
    pessoas = [{"id": "arruda", "partido": "REPUBLICANOS"}, {"id": "nova", "partido": "XYZ"}]
    arruda, nova = composicao.com_dados_da_eleicao(pessoas, bh, partidos.sigla)
    assert (arruda["partido"], arruda["votos_2024"] > 0, arruda["condicao"]) == (
        "Republicanos",
        True,
        "titular",
    )
    assert (nova["partido"], nova["condicao"]) == ("XYZ", None)


# Banco -----------------------------------------------------------------------------------------


def _ordenado(montado):
    return {k: sorted((sorted(dict(d).items()) for d in v), key=repr) for k, v in montado.items()}


def test_grava_e_le_de_volta(conn, hoje, eleitos, partidos):
    fontes.sincronizar(conn, fontes.carregar())
    for dia in ("2026-12-26", "2026-12-29"):
        banco.gravar(
            conn,
            [RawItem(source_id="cmbh_vereadores", url="u", payload=retrato(dia, hoje))],
            [],
        )
    composicao.sincronizar(conn)
    composicao.sincronizar(conn)  # refazer não duplica
    lido, da_tabela = composicao.ler(conn)
    montado = montar(composicao.retratos(conn), eleitos, partidos)
    assert len(composicao.retratos(conn)) == 2
    assert _ordenado(lido) == _ordenado(montado)
    assert {p["sigla"]: p["cor"] for p in da_tabela.lista}["PL"] == "#234375"
    assert conn.execute("select count(*) from civico.mandato where fim is null").fetchone()[0] == 41

    atuais = exportar._versoes_atuais(conn.cursor(row_factory=dict_row), "cmbh_vereadores")
    dados = exportar.montar(
        [], [], [], [], {}, [], [], [], datetime(2026, 12, 30, 12, tzinfo=UTC),
        vereadores=atuais, composicao_bh=lido, partidos=da_tabela,
    )  # fmt: skip
    assert len(dados["composicao"]["cmbh"]["em_exercicio"]) == 41
    assert dados["partidos"]["lista"][0]["cor"].startswith("#")
    assert {v["partido"] for v in dados["vereadores"]} >= {"Republicanos", "Podemos", "União"}


def test_exportar_antes_da_primeira_carga_monta_dos_retratos(conn, hoje):
    fontes.sincronizar(conn, fontes.carregar())
    banco.gravar(
        conn,
        [RawItem(source_id="cmbh_vereadores", url="u", payload=retrato("2026-12-26", hoje))],
        [],
    )
    montado, _ = exportar.ler_composicao(conn)
    assert len(montado["atores"]) == 42
