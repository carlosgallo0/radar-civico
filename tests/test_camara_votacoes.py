import json
from datetime import UTC, date, datetime

import pytest

import connectors.camara_votacoes as modulo
from connectors.camara_votacoes import API, ConectorCamaraVotacoes, lista, nominal, resumo
from connectors.leis import RespostaInesperada

HOJE = date(2026, 12, 16)
DESDE = datetime(2026, 12, 13, 12, tzinfo=UTC)
LISTA = lista(date(2026, 12, 13), HOJE)
PAGINA_2 = (
    f"{API}/votacoes?idOrgao=180&dataInicio=2026-12-13&dataFim=2026-12-16"
    "&ordem=ASC&ordenarPor=dataHoraRegistro&pagina=2&itens=100"
)
# Duas nominais com os votos (uma com orientação do Governo, outra sem), uma nominal cujos votos
# a Câmara ainda não publicou e uma simbólica, que não pede acesso nenhum.
ARQUIVOS = {
    LISTA: "lista_1.json",
    PAGINA_2: "lista_2.json",
}
for vid in ("2647154-30", "2660024-36"):
    ARQUIVOS[f"{API}/votacoes/{vid}"] = f"{vid}.json"
    ARQUIVOS[f"{API}/votacoes/{vid}/votos"] = f"{vid}_votos.json"
    ARQUIVOS[f"{API}/votacoes/{vid}/orientacoes"] = f"{vid}_orientacoes.json"
ARQUIVOS[f"{API}/votacoes/2579088-31"] = "2579088-31.json"
ARQUIVOS[f"{API}/votacoes/2579088-31/votos"] = "2579088-31_votos.json"


class ClienteFalso:
    def __init__(self, fixture, trocar=None):
        self._fixture = fixture
        self._trocar = trocar or {}
        self.pedidos: list[str] = []

    def obter(self, url, cabecalhos=None):
        self.pedidos.append(url)
        assert cabecalhos == {"Accept": "application/json"}
        if url in self._trocar:
            troca = self._trocar[url]
            return troca if isinstance(troca, bytes) else json.dumps(troca).encode()
        return self._fixture(f"camara_votacoes/{ARQUIVOS[url]}")


def coletar(fixture, trocar=None):
    cliente = ClienteFalso(fixture, trocar)
    raws = ConectorCamaraVotacoes("camara_votacoes", cliente, hoje=HOJE).fetch(DESDE)
    return raws, cliente


def test_so_as_nominais_e_so_as_que_tem_votos(fixture):
    raws, cliente = coletar(fixture)
    assert [r.payload["id"] for r in raws] == ["2647154-30", "2660024-36"]
    assert all(r.source_id == "camara_votacoes" for r in raws)
    # A simbólica não pede acesso; a nominal sem votos não chega a pedir as orientações.
    assert not any("2655687-35" in p for p in cliente.pedidos)
    assert f"{API}/votacoes/2579088-31/orientacoes" not in cliente.pedidos
    assert cliente.pedidos[:2] == [LISTA, PAGINA_2]


def test_a_votacao_com_orientacao_do_governo(fixture):
    [mpv, _], _ = coletar(fixture)
    p = mpv.payload
    assert mpv.url == f"{API}/votacoes/2647154-30"
    assert p["casa"] == "camara"
    assert p["data"] == "2026-12-15"
    assert p["registrada_em"] == "2026-12-15T20:42:24"
    assert p["aprovada"] is True
    assert p["descricao"].endswith("Sim: 365; Não: 105; Abstenção: 1; Total: 471.")
    assert p["abertura"] == "Votação, quanto ao mérito, em turno único."
    [mp] = p["proposicoes"]
    assert (mp["id"], mp["sigla"], mp["numero"], mp["ano"]) == ("2647154", "MPV", 1393, 2026)
    assert mp["url"].endswith("idProposicao=2647154")
    orientacao = {o["bancada"]: o for o in p["orientacoes"]}
    assert orientacao["Governo"] == {"bancada": "Governo", "tipo": "bloco", "voto": "Sim"}
    assert orientacao["Oposição"]["voto"] == "Não"
    assert orientacao["PL"] == {"bancada": "PL", "tipo": "partido", "voto": "Não"}
    # Sem orientação ("") fica fora.
    assert "PRD" not in orientacao and "Maioria" not in orientacao


def test_os_votos_sem_email_nem_foto(fixture):
    [mpv, _], _ = coletar(fixture)
    votos = mpv.payload["votos"]
    assert [v["voto"] for v in votos].count("Sim") == 3
    assert {v["voto"] for v in votos} == {"Sim", "Não", "Abstenção", "Artigo 17"}
    motta = next(v for v in votos if v["voto"] == "Artigo 17")
    assert motta == {
        "id": "160674",
        "nome": "Hugo Motta",
        "partido": "REPUBLICANOS",
        "uf": "PB",
        "voto": "Artigo 17",
    }
    assert [int(v["id"]) for v in votos] == sorted(int(v["id"]) for v in votos)
    assert "@" not in json.dumps(mpv.payload)


def test_a_votacao_sem_orientacao_do_governo(fixture):
    [_, destaque], _ = coletar(fixture)
    p = destaque.payload
    assert p["aprovada"] is False
    assert [(o["bancada"], o["voto"]) for o in p["orientacoes"]] == [
        ("Fdr PT-PCdoB-PV", "Não"),
        ("PL", "Sim"),
    ]
    assert p["proposicoes"][0]["sigla"] == "PLP"


def test_o_item_tem_o_placar(fixture):
    [mpv, _], _ = coletar(fixture)
    [item] = ConectorCamaraVotacoes("camara_votacoes", None).parse(mpv)
    assert item.tipo == "indicador"
    assert item.url == mpv.url
    assert item.titulo == (
        "Câmara, votação nominal: Aprovada a Medida Provisória nº 1.393 de 2026, "
        "na forma do Projeto de Lei de Conversão, ressalvados os destaques"
    )
    assert item.linha_fina == "Sim 3, Não 2, Abstenção 1, Artigo 17 1"
    assert item.publicado_em.isoformat() == "2026-12-15T20:42:24-03:00"


def test_no_maximo_tantas_por_rodada_das_mais_antigas(fixture, monkeypatch):
    monkeypatch.setattr(modulo, "MAXIMO_DE_VOTACOES", 1)
    raws, cliente = coletar(fixture)
    assert [r.payload["id"] for r in raws] == ["2647154-30"]
    assert not any("2660024-36" in p for p in cliente.pedidos)


def test_janela_de_no_maximo_tres_meses(fixture):
    cliente = ClienteFalso(fixture)
    antigo = datetime(2026, 1, 1, tzinfo=UTC)
    longe = lista(date(2026, 9, 18), HOJE)
    cliente._trocar = {longe: {"dados": [], "links": []}}
    assert ConectorCamaraVotacoes("camara_votacoes", cliente, hoje=HOJE).fetch(antigo) == []
    assert cliente.pedidos == [longe]


def test_uma_votacao_com_resposta_estranha_fica_para_depois(fixture):
    raws, _ = coletar(fixture, trocar={f"{API}/votacoes/2660024-36/votos": b"<html>"})
    assert [r.payload["id"] for r in raws] == ["2647154-30"]


def test_muitas_falhas_param_a_fonte(fixture, monkeypatch):
    monkeypatch.setattr(modulo, "MAXIMO_DE_FALHAS", 0)
    with pytest.raises(RespostaInesperada):
        coletar(fixture, trocar={f"{API}/votacoes/2660024-36/votos": b"<html>"})


def test_lista_estranha_para_a_fonte(fixture):
    with pytest.raises(RespostaInesperada):
        coletar(fixture, trocar={LISTA: {"title": "Bad Request", "status": 400}})


@pytest.mark.parametrize(
    "descricao, esperado",
    [
        ("Mantido o texto. Sim: 400; Não: 13; Abstenção: 1; Total: 414.", True),
        ("Rejeitada a Emenda de Plenário n. 8. Sim: 115; Não: 161; Total: 276.", True),
        ("Aprovado o Projeto de Lei nº 805, de 2024.", False),
        ("Aprovado o Requerimento de Simone Tebet.", False),
        (None, False),
    ],
)
def test_nominal(descricao, esperado):
    assert nominal(descricao) is esperado


def test_resumo_tira_o_placar():
    assert resumo("Mantido o texto. Sim: 400; Não: 13; Total: 414.") == "Mantido o texto"
