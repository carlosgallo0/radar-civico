from datetime import date

import pytest

from connectors.cmbh_comissoes import LISTA, PAGINA_DA_REUNIAO
from connectors.leis import RespostaInesperada
from pipeline import carga_comissoes
from pipeline.carga_comissoes import BUSCA, ler_busca, orgaos, reunioes_desde

SAUDE = "22c907f780244c44a01024b0bb2a00100"
LEGISLACAO = "22c907f780244c44a01024ae5409e00e4"
SAUDE_45 = "2c907f769e5062dd019e8eca7103546a"


@pytest.fixture
def com(fixture):
    return lambda nome: fixture(f"cmbh_comissoes/{nome}")


def html(com, nome):
    return com(nome).decode("utf-8")


def test_codigos_das_comissoes(com):
    codigos = orgaos(html(com, "busca_orgaos.html"))
    assert codigos["legislacao e justica"] == LEGISLACAO
    assert codigos["saude e saneamento"] == SAUDE
    assert codigos["mulheres"] == "22c907f7669c9b0d90169d9d0f77100c3"
    # Plenário, Mesa e as temporárias, que a busca junta pelo tipo, ficam de fora.
    assert "plenario" not in codigos
    assert not any("especial" in nome or "inquerito" in nome for nome in codigos)


def test_busca_que_mudou_e_erro():
    with pytest.raises(RespostaInesperada):
        orgaos("<html><body>Manutenção</body></html>")
    with pytest.raises(RespostaInesperada):
        ler_busca("<html><body>Manutenção</body></html>")


def test_pagina_de_resultados(com):
    reunioes = ler_busca(html(com, "busca_saude_1.html"))
    assert len(reunioes) == 7
    assert reunioes[0] == {
        "id": SAUDE_45,
        "titulo": "45ª Reunião Ordinária",
        "dia": "2026-12-23",
        "finalidade": None,
        "cancelada": False,
    }
    assert reunioes[1]["titulo"] == "Visita técnica"
    assert reunioes[2]["titulo"] == "Audiência Pública - Reunião Extraordinária"


def test_reunioes_desde(com):
    paginas = {"1": "busca_saude_1.html", "2": "busca_legislacao_8.html"}
    pedidos = []

    def consultar(campos):
        pedidos.append(campos)
        return html(com, paginas[campos["paginaRequerida"]])

    achadas = list(reunioes_desde(consultar, SAUDE, date(2026, 1, 1), date(2026, 12, 22)))
    # A de 23/12 ainda não aconteceu e as visitas não têm pauta; a página 2 para em 2025.
    dias = [r["dia"] for r in achadas]
    assert dias[:3] == ["2026-12-18", "2026-12-16", "2026-12-15"]
    assert dias[-1] == "2026-02-03"
    assert not any(r["titulo"].startswith("Visita") for r in achadas)
    assert [p["paginaRequerida"] for p in pedidos] == ["1", "2"]
    assert {p["orgaoPromotor"] for p in pedidos} == {SAUDE}


class ClienteFalso:
    """Todas as comissões respondem com a página de Saúde, que o portal repete se pedirem a 2."""

    def __init__(self, com):
        self.com, self.consultas, self.downloads = com, [], []

    def obter(self, url):
        if url == LISTA:
            return self.com("comissoes.html")
        if url == BUSCA:
            return self.com("busca_orgaos.html")
        self.downloads.append(url)
        return self.com("resultado_saude_45.docx")

    def consultar(self, url, campos):
        if url.endswith("pesquisar.php"):
            self.consultas.append(campos["orgaoPromotor"])
            return self.com("busca_saude_1.html")
        return self.com("reuniao_saude_45.html")


def test_carga(com, monkeypatch):
    gravadas = []
    monkeypatch.setattr(carga_comissoes, "hoje_em_bh", lambda: date(2026, 12, 26))
    monkeypatch.setattr(carga_comissoes, "ja_gravadas", lambda conn: {PAGINA_DA_REUNIAO + SAUDE_45})
    monkeypatch.setattr(
        carga_comissoes.banco, "gravar", lambda conn, raws, itens: gravadas.extend(raws)
    )
    cliente = ClienteFalso(com)
    conta = carga_comissoes.carregar(None, cliente, date(2026, 12, 1), minutos=60)
    # Legislação e Justiça primeiro; as 9 permanentes têm código na busca, e a segunda página,
    # repetida, encerra cada uma.
    assert cliente.consultas[:2] == [LEGISLACAO, LEGISLACAO]
    assert len(cliente.consultas) == 2 * 9
    # 7 na página: 3 visitas, a que já estava no banco e 3 novas. Nas outras comissões, as
    # mesmas reuniões (como numa reunião conjunta) já foram gravadas.
    assert conta == {
        "gravadas": 3,
        "sem_documento": 0,
        "ja_tinha": 1 + 8 * 4,
        "erros": 0,
        "acabou": True,
    }
    assert len(cliente.downloads) == 3
    primeira = gravadas[0].payload
    assert primeira["registro"] == "reuniao"
    assert primeira["comissao"] == "Legislação e Justiça"
    assert primeira["dia"] == "2026-12-18"
    assert primeira["itens"]


def test_carga_para_no_prazo(com, monkeypatch):
    monkeypatch.setattr(carga_comissoes, "hoje_em_bh", lambda: date(2026, 12, 26))
    monkeypatch.setattr(carga_comissoes, "ja_gravadas", lambda conn: set())
    monkeypatch.setattr(carga_comissoes.banco, "gravar", lambda *_: None)
    conta = carga_comissoes.carregar(None, ClienteFalso(com), date(2026, 12, 1), minutos=0)
    assert conta["acabou"] is False
    assert conta["gravadas"] == 0
