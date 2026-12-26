from datetime import UTC, date, datetime

import pytest

from connectors import cmbh_comissoes
from connectors.cmbh_comissoes import (
    LISTA,
    ConectorCmbhComissoes,
    documento_da_reuniao,
    escolher_reunioes,
    ler_comissao,
    ler_lista,
    ler_pauta,
)
from connectors.cmbh_plenario import paragrafos_do_docx
from connectors.leis import RespostaInesperada

SAUDE_45 = "2c907f769e5062dd019e8eca7103546a"
LEGISLACAO_44 = "2c907f769e5062dd019e8ed14df454b4"


@pytest.fixture
def com(fixture):
    return lambda nome: fixture(f"cmbh_comissoes/{nome}")


def html(com, nome):
    return com(nome).decode("utf-8")


def test_lista_das_comissoes(com):
    lista = ler_lista(html(com, "comissoes.html"))
    assert len(lista["permanentes"]) == 9
    assert lista["permanentes"][3] == {
        "nome": "Legislação e Justiça",
        "tipo": "permanente",
        "url": "https://www.cmbh.mg.gov.br/atividade-legislativa/comissoes/legislacao-e-justica",
    }
    tipos = [c["tipo"] for c in lista["temporarias"]]
    assert tipos.count("cpi") == 2
    assert tipos.count("estudo") == 1
    cpi = next(c for c in lista["temporarias"] if c["tipo"] == "cpi")
    assert cpi["nome"] == "Requerimento 1006/2026 - CPI - Educação"
    assert cpi["grupo"] == "Parlamentar de Inquérito"
    # "Suspensas" e "Encerradas" não são comissões.
    assert not any("Encerradas" in c["nome"] for c in lista["temporarias"])


def test_lista_que_mudou_e_erro():
    with pytest.raises(RespostaInesperada):
        ler_lista("<html><body>Página não encontrada</body></html>")


def test_comissao_permanente(com):
    saude = ler_comissao(html(com, "saude.html"))
    assert saude["reuniao_fixa"] == {
        "dia": "Quarta-feira",
        "hora": "13:00",
        "local": "Plenário Helvécio Arantes",
    }
    assert saude["assuntos"][3] == "limpeza urbana, coleta seletiva e aterro sanitário"
    efetivos = [m for m in saude["membros"] if not m["suplente"]]
    assert [(m["nome"], m["cargo"]) for m in efetivos] == [
        ("José Ferreira", "Presidente"),
        ("Maninho Félix", "Vice-Presidente"),
        ("Dr. Bruno Pedralva", None),
        ("Helinho da Farmácia", None),
        ("Neném da Farmácia", None),
    ]
    assert len(saude["membros"]) == 10
    [primeira, visita, cancelada, *_] = saude["anteriores"]
    assert primeira == {
        "id": SAUDE_45,
        "titulo": "45ª Reunião Ordinária",
        "dia": "2026-12-23",
        "finalidade": None,
        "cancelada": False,
    }
    assert visita["titulo"] == "Visita técnica"
    assert visita["finalidade"].startswith("Fiscalizar e avaliar as condições")
    assert cancelada["cancelada"]
    assert cancelada["finalidade"] == (
        "Debater a segurança nas unidades de saúde mental do Município de Belo Horizonte."
    )
    assert saude["proximas"] == []


def test_cpi_tem_prazo_e_membros(com):
    cpi = ler_comissao(html(com, "cpi_educacao.html"))
    assert cpi["prazo"] == "2027-05-31"
    assert cpi["reuniao_fixa"] is None
    assert len([m for m in cpi["membros"] if not m["suplente"]]) == 7


def test_comissao_de_estudo_tem_relator(com):
    estudo = ler_comissao(html(com, "estudo.html"))
    cargos = {m["nome"]: m["cargo"] for m in estudo["membros"] if m["cargo"]}
    assert cargos == {"Fernanda Pereira Altoé": "Relator", "Bruno Miranda": "Presidente"}


def test_pagina_sem_composicao_e_erro():
    with pytest.raises(RespostaInesperada):
        ler_comissao("<html><body><h1>Saúde</h1></body></html>")


def test_prefere_o_resultado_a_pauta(com):
    documento, endereco = documento_da_reuniao(html(com, "reuniao_legislacao_44.html"))
    assert documento == "resultado"
    assert endereco.endswith("idDocReuniao=2c907f76a1e3a5a801a29ee2bef33aea")
    # Sem resultado nem pauta, nada.
    assert documento_da_reuniao("<ul><li><h4>Ata</h4><a href='x.pdf'>x.pdf</a></li></ul>") == (
        None,
        None,
    )


def test_pauta_de_legislacao_e_justica(com):
    pauta = ler_pauta(paragrafos_do_docx(com("resultado_legislacao_44.docx")))
    assert pauta["situacao"] == "Reunião realizada"
    assert pauta["audiencia"] is None
    assert len(pauta["itens"]) == 36
    primeiro = pauta["itens"][0]
    assert primeiro["sigla"] == "PL"
    assert (primeiro["numero"], primeiro["ano"], primeiro["turno"]) == ("41", "2025", "2º turno")
    assert primeiro["autores"] == [{"nome": "Flávia Borja", "partido": None, "parlamentar": True}]
    assert primeiro["relator"] == "Fernanda Pereira Altoé"
    assert primeiro["resultado"] == "Aprovado o parecer"
    assert primeiro["ementa"].startswith("Projeto de Lei dispõe sobre a proibição")
    do_executivo = next(i for i in pauta["itens"] if i["numero"] == "969")
    assert do_executivo["autores"] == [
        {"nome": "Prefeitura", "partido": None, "parlamentar": False}
    ]
    assert do_executivo["resultado"] == "Aprovada a diligência"
    retirado = next(i for i in pauta["itens"] if i["numero"] == "965")
    assert retirado["resultado"].startswith("Retirado de pauta")
    assert "parecer" not in retirado  # o parecer veio em branco


def test_pauta_de_requerimentos_sem_quorum(com):
    pauta = ler_pauta(paragrafos_do_docx(com("resultado_saude_45.docx")))
    assert pauta["situacao"] == "Reunião não realizada por falta de quórum"
    [primeiro, *_] = pauta["itens"]
    assert primeiro["sigla"] is None
    assert primeiro["especie"] == "Requerimento de comissão"
    assert primeiro["solicitacao"] == "Pedido de informação"
    assert primeiro["finalidade"].startswith("Obter informações acerca")
    assert primeiro["resultado"] == "Transferida para a reunião seguinte"
    audiencia = next(i for i in pauta["itens"] if i["numero"] == "4383")
    assert audiencia["solicitacao"] == "Realização de audiência pública"
    assert audiencia["data"] == "03 de fevereiro de 2027"
    assert audiencia["autores"][0]["nome"] == "Dra. Michelly Siqueira"


def test_pauta_antes_da_reuniao_nao_tem_resultado(com):
    pauta = ler_pauta(paragrafos_do_docx(com("pauta_saude_45.docx")))
    assert pauta["situacao"] is None
    assert len(pauta["itens"]) == 8
    assert all(i["resultado"] is None for i in pauta["itens"])


def _reuniao(id, dia, titulo="Reunião Ordinária", cancelada=False):
    return {"id": id, "dia": dia, "titulo": titulo, "finalidade": None, "cancelada": cancelada}


def test_escolhe_as_recentes_e_as_proximas_sem_visitas():
    comissoes = [
        {
            "nome": "A",
            "anteriores": [
                _reuniao("a1", "2026-12-15"),
                _reuniao("a2", "2026-12-14", "Visita técnica"),
                _reuniao("a3", "2026-12-13", cancelada=True),
                _reuniao("a4", "2026-12-01"),  # antes da última coleta
            ],
            "proximas": [_reuniao("a5", "2026-12-17"), _reuniao("a6", "2026-12-30")],
        },
        {"nome": "B", "anteriores": [_reuniao("b1", "2026-12-16")], "proximas": []},
    ]
    escolhidas = [
        r["id"] for _, r in escolher_reunioes(comissoes, date(2026, 12, 10), date(2026, 12, 16))
    ]
    assert escolhidas == ["b1", "a1", "a5"]


def test_no_maximo_cinco_reunioes():
    comissoes = [
        {
            "nome": "A",
            "anteriores": [_reuniao(f"r{i}", f"2026-12-{i:02d}") for i in range(1, 11)],
            "proximas": [],
        }
    ]
    escolhidas = list(escolher_reunioes(comissoes, date(2026, 12, 1), date(2026, 12, 10)))
    assert [r["id"] for _, r in escolhidas] == ["r10", "r9", "r8", "r7", "r6"]


class ClienteFalso:
    """A lista tem 9 permanentes e 3 temporárias com página; todas respondem com a de Saúde."""

    def __init__(self, com):
        self.com, self.paginas, self.consultas, self.downloads = com, [], [], []

    def obter(self, url):
        if "download" in url:
            self.downloads.append(url)
            return self.com("resultado_saude_45.docx")
        self.paginas.append(url)
        if url == LISTA:
            return self.com("comissoes.html")
        if "/temporarias/cpi/" in url:
            return self.com("cpi_educacao.html")
        if "/temporarias/" in url:
            return self.com("estudo.html")
        return self.com("saude.html")

    def consultar(self, url, campos):
        self.consultas.append(campos["urlReuniao"])
        return self.com("reuniao_saude_45.html")


def test_coleta(com, monkeypatch):
    monkeypatch.setattr(cmbh_comissoes, "hoje_em_bh", lambda: date(2026, 12, 26))
    cliente = ClienteFalso(com)
    conector = ConectorCmbhComissoes("cmbh_comissoes", cliente)
    raws = conector.fetch(datetime(2026, 12, 22, 12, tzinfo=UTC))
    # A lista, 9 permanentes e 3 temporárias (2 CPIs e a de estudo).
    assert len(cliente.paginas) == 1 + 9 + 3
    # De 22/12 para cá, a Saúde (que todas imitam) teve só a 45ª: uma visita, um só id.
    assert cliente.consultas == [cmbh_comissoes.DETALHE + SAUDE_45]
    assert len(cliente.downloads) == 1
    registros = [r.payload["registro"] for r in raws]
    assert registros == ["lista"] + ["comissao"] * 12 + ["reuniao"]
    reuniao = raws[-1]
    assert (
        reuniao.url
        == f"https://www.cmbh.mg.gov.br/atividade-legislativa/pesquisar-reunioes/{SAUDE_45}"
    )
    assert reuniao.payload["comissao"] == "Administração Pública e Segurança Pública"
    assert reuniao.payload["documento"] == "resultado"
    assert len(reuniao.payload["itens"]) == 8
    titulos = [item.titulo for raw in raws for item in conector.parse(raw)]
    assert titulos[0] == "Comissões da Câmara de BH"
    assert titulos[1] == "Comissão: Administração Pública e Segurança Pública"
    assert titulos[-1] == "Administração Pública e Segurança Pública: 45ª Reunião Ordinária"
