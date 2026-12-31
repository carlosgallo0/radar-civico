import json
from datetime import UTC, date, datetime

import pytest

from connectors.leis import RespostaInesperada
from connectors.senado_votacoes import (
    MATERIA,
    ConectorSenadoVotacoes,
    orientacoes,
    votacoes,
)

HOJE = date(2026, 12, 16)
DESDE = datetime(2026, 12, 13, 12, tzinfo=UTC)
VOTACOES = votacoes(date(2026, 12, 13), HOJE)
ORIENTACOES = orientacoes(date(2026, 12, 13), HOJE)
# Três votações abertas (uma com orientação Sim do Governo, uma com Governo liberado, uma sem o
# Governo), uma secreta e uma aberta cujos votos o Senado ainda não publicou.
ARQUIVOS = {VOTACOES: "votacao.json", ORIENTACOES: "orientacoes.json"}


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
        return self._fixture(f"senado_votacoes/{ARQUIVOS[url]}")


def coletar(fixture, trocar=None):
    cliente = ClienteFalso(fixture, trocar)
    raws = ConectorSenadoVotacoes("senado_votacoes", cliente, hoje=HOJE).fetch(DESDE)
    return raws, cliente


def test_a_secreta_fica_fora_inteira(fixture):
    raws, cliente = coletar(fixture)
    assert [r.payload["id"] for r in raws] == ["7132", "7133", "7136"]
    assert cliente.pedidos == [VOTACOES, ORIENTACOES]
    texto = json.dumps([r.payload for r in raws], ensure_ascii=False)
    assert "7104" not in texto and "Votou" not in texto


def test_a_votacao_com_orientacao_do_governo(fixture):
    [pl, _, _], _ = coletar(fixture)
    p = pl.payload
    assert pl.url == f"{MATERIA}/{p['proposicoes'][0]['id']}#votacao-7132"
    assert p["casa"] == "senado"
    assert p["data"] == "2026-12-16"
    assert p["registrada_em"] == "2026-12-16T18:06:51"
    assert p["aprovada"] is True
    [materia] = p["proposicoes"]
    assert (materia["sigla"], materia["numero"], materia["ano"]) == ("PL", "4675", 2025)
    orientacao = {o["bancada"]: o for o in p["orientacoes"]}
    assert orientacao["Governo"] == {"bancada": "Governo", "tipo": "bloco", "voto": "Sim"}
    assert orientacao["Oposição"]["voto"] == "Não"
    assert orientacao["PL"] == {"bancada": "PL", "tipo": "partido", "voto": "Não"}
    assert orientacao["B.Feminina"] == {
        "bancada": "B.Feminina",
        "tipo": "bloco",
        "voto": "Liberado",
    }


def test_governo_liberado_e_sem_governo(fixture):
    [_, liberado, sem], _ = coletar(fixture)
    gov = {o["bancada"]: o["voto"] for o in liberado.payload["orientacoes"]}
    assert gov["Governo"] == "Liberado"
    assert "UNIÃO" not in gov  # orientação vazia fica fora
    assert "Governo" not in {o["bancada"] for o in sem.payload["orientacoes"]}


def test_os_votos(fixture):
    [pl, _, _], _ = coletar(fixture)
    votos = pl.payload["votos"]
    assert {v["voto"] for v in votos} == {"Sim", "Não", "AP", "Presidente (art. 51 RISF)"}
    davi = next(v for v in votos if v["voto"].startswith("Presidente"))
    assert davi == {
        "id": "3830",
        "nome": "Davi Alcolumbre",
        "partido": davi["partido"],
        "uf": "AP",
        "voto": "Presidente (art. 51 RISF)",
    }
    assert [int(v["id"]) for v in votos] == sorted(int(v["id"]) for v in votos)
    assert all(set(v) == {"id", "nome", "partido", "uf", "voto"} for v in votos)


def test_o_item_tem_o_placar(fixture):
    [pl, _, _], _ = coletar(fixture)
    [item] = ConectorSenadoVotacoes("senado_votacoes", None).parse(pl)
    assert item.tipo == "indicador"
    assert item.url == pl.url
    assert item.titulo.startswith("Senado: Votação nominal")
    assert item.linha_fina == "Sim 3, Não 2, AP 1, Presidente (art. 51 RISF) 1"
    assert item.publicado_em.isoformat() == "2026-12-16T18:06:51-03:00"


def test_so_secretas_nem_pede_as_orientacoes(fixture):
    so_secreta = [v for v in json.loads(fixture("senado_votacoes/votacao.json"))]
    so_secreta = [v for v in so_secreta if v["votacaoSecreta"] == "S"]
    raws, cliente = coletar(fixture, trocar={VOTACOES: so_secreta})
    assert raws == []
    assert cliente.pedidos == [VOTACOES]


def test_janela_comeca_na_ultima_coleta(fixture):
    cliente = ClienteFalso(fixture)
    url = votacoes(date(2026, 11, 30), HOJE)
    cliente._trocar = {url: []}
    desde = datetime(2026, 11, 30, 12, tzinfo=UTC)
    assert ConectorSenadoVotacoes("senado_votacoes", cliente, hoje=HOJE).fetch(desde) == []
    assert cliente.pedidos == [url]


@pytest.mark.parametrize(
    "url, resposta",
    [
        (VOTACOES, b"<html>"),
        (VOTACOES, {"erro": "fora do ar"}),
        (ORIENTACOES, {"erro": "fora do ar"}),
    ],
)
def test_resposta_estranha_para_a_fonte(fixture, url, resposta):
    with pytest.raises(RespostaInesperada):
        coletar(fixture, trocar={url: resposta})
