import io
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from connectors import inmet_historico
from pipeline import painel

FIXTURES = Path(__file__).parent / "fixtures" / "inmet_historico"


def zip_do_ano(ano):
    return (FIXTURES / f"{ano}.zip").read_bytes()


class Cliente:
    def __init__(self, sem=()):
        self.pedidos = []
        self.sem = sem

    def obter(self, url, maximo=None):
        self.pedidos.append(url)
        ano = int(url.rsplit("/", 1)[1][:4])
        if ano in self.sem:
            resposta = httpx.Response(404, request=httpx.Request("GET", url))
            raise httpx.HTTPStatusError("404", request=resposta.request, response=resposta)
        return zip_do_ano(ano)


@pytest.fixture
def hoje(monkeypatch):
    class Relogio(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 21, 12, tzinfo=tz)

    monkeypatch.setattr(inmet_historico, "datetime", Relogio)


def test_so_a_pampulha_e_so_dia_medido_inteiro():
    contado = inmet_historico.contar(inmet_historico.ler_estacao(zip_do_ano(2026)))
    # A Cercadinho teve 40 °C no mesmo dia e não entra; 9/8 teve só 10 horas medidas.
    assert contado == {
        "ate": "2026-11-30",
        "dias_medidos": 2,
        "maxima": 36.6,
        "quentes": ["01-05"],
    }


def test_32_graus_em_cheio_conta():
    contado = inmet_historico.contar(inmet_historico.ler_estacao(zip_do_ano(2025)))
    assert contado["quentes"] == ["01-20", "10-01", "12-31"]
    assert contado["ate"] == "2025-12-31"


def test_zip_sem_a_estacao_avisa():
    vazio = io.BytesIO()
    with zipfile.ZipFile(vazio, "w") as zf:
        zf.writestr("INMET_SE_MG_F501_BELO HORIZONTE - CERCADINHO.CSV", "Data;Hora UTC\n")
    with pytest.raises(inmet_historico.ArquivoMudou):
        inmet_historico.ler_estacao(vazio.getvalue())


def test_medicao_que_falhou_nao_vira_numero():
    assert inmet_historico.numero("-9999") is None
    assert inmet_historico.numero("") is None
    assert inmet_historico.numero("32,4") == 32.4


def test_conector_le_este_ano_e_o_anterior(hoje):
    cliente = Cliente()
    conector = inmet_historico.ConectorInmetHistorico("inmet_historico", cliente)
    raws = conector.fetch(datetime.now(UTC))
    assert [r.payload["ano"] for r in raws] == [2025, 2026]
    assert cliente.pedidos[1] == "https://portal.inmet.gov.br/uploads/dadoshistoricos/2026.zip"
    assert conector.parse(raws[1])[0].titulo == "Dias de calor forte na Pampulha em 2026"


def test_em_janeiro_o_ano_novo_ainda_nao_existe(hoje):
    raws = inmet_historico.ConectorInmetHistorico("x", Cliente(sem={2026})).fetch(datetime.now(UTC))
    assert [r.payload["ano"] for r in raws] == [2025]
    with pytest.raises(httpx.HTTPStatusError):
        inmet_historico.ConectorInmetHistorico("x", Cliente(sem={2025})).fetch(datetime.now(UTC))


def test_resumo_compara_com_o_mesmo_periodo(hoje):
    raws = inmet_historico.ConectorInmetHistorico("x", Cliente()).fetch(datetime.now(UTC))
    velho = {"url": "https://x.example/2024.zip", "payload": {**raws[0].payload, "ano": 2024}}
    linhas = [velho] + [{"url": r.url, "payload": r.payload} for r in raws]
    resumo = painel.preparar(linhas)["calor"]
    assert [(a["ano"], a["total"]) for a in resumo["anos"]] == [(2024, 3), (2025, 3), (2026, 1)]
    # Até 30/11 de 2025, os dias quentes foram 20/1 e 1/10: o 31/12 fica de fora.
    assert resumo["parcial"] == {"ano": 2026, "ate": "2026-11-30", "total": 1, "antes": 2}
    assert resumo["url"] == inmet_historico.PAGINA


def test_ano_fechado_nao_tem_parcial():
    linha = {
        "url": "u",
        "payload": {
            "indicador": "calor",
            "ano": 2025,
            "ate": "2025-12-31",
            "dias_medidos": 365,
            "quentes": ["01-20"],
        },
    }
    assert painel.preparar([linha])["calor"]["parcial"] is None
