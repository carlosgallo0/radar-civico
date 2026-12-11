"""Um erro numa fonte, seja qual for, não pode parar as outras. Aqui, sem banco."""

import signal
import time
from contextlib import nullcontext

import psycopg
import pytest

from pipeline import banco, coletar, fontes

FONTES = [fontes.Fonte(id=i, nome=i, tipo="rss") for i in "abcde"]


@pytest.fixture
def sem_banco(monkeypatch):
    monkeypatch.setattr(banco, "conectar", lambda: nullcontext())
    monkeypatch.setattr(banco, "coletada_ha_pouco", lambda *_: False)
    monkeypatch.setattr(banco, "iniciar_run", lambda *_: 1)
    monkeypatch.setattr(banco, "finalizar_run", lambda *_, **__: None)
    monkeypatch.setattr(banco, "desde_quando", lambda *_: None)
    monkeypatch.setattr(banco, "gravar", lambda *_: 0)


def coletar_com(monkeypatch, quebrar):
    """Coleta todas; `quebrar` recebe o id da fonte e faz o que quiser."""

    class Conector:
        def __init__(self, fonte):
            self.fonte = fonte

        def fetch(self, since):
            quebrar(self.fonte.id)
            return []

    monkeypatch.setattr(fontes, "criar_conector", lambda fonte, _: Conector(fonte))
    return {r["fonte"]: r["erro"] for r in coletar.coletar_todas(FONTES, None)}


@pytest.mark.parametrize("erro", [ValueError("x"), psycopg.OperationalError("caiu"), KeyError(1)])
def test_uma_fonte_cai_e_as_outras_seguem(sem_banco, monkeypatch, erro):
    def quebrar(fonte):
        if fonte == "b":
            raise erro

    resultado = coletar_com(monkeypatch, quebrar)
    assert [f for f, e in resultado.items() if e] == ["b"]
    assert list(resultado) == list("abcde")


def test_banco_falha_ao_registrar_o_fim_de_uma(sem_banco, monkeypatch):
    chamadas = iter([psycopg.OperationalError("caiu"), None, None, None, None])

    def finalizar(*_, **__):
        if erro := next(chamadas):
            raise erro

    monkeypatch.setattr(banco, "finalizar_run", finalizar)
    resultado = coletar_com(monkeypatch, lambda _: None)
    assert [f for f, e in resultado.items() if e] == ["a"]


def test_banco_fora_do_ar_para_de_insistir(monkeypatch):
    def conectar():
        raise psycopg.OperationalError("fora do ar")

    monkeypatch.setattr(banco, "conectar", conectar)
    assert len(coletar.coletar_todas(FONTES, None)) == coletar.QUEDAS_SEGUIDAS


@pytest.mark.skipif(not hasattr(signal, "SIGALRM"), reason="o Windows não tem SIGALRM")
def test_fonte_travada_nao_segura_as_outras(sem_banco, monkeypatch):
    monkeypatch.setattr(coletar, "LIMITE_POR_FONTE", 1)
    resultado = coletar_com(monkeypatch, lambda f: time.sleep(10) if f == "b" else None)
    assert resultado["b"] == "TempoEsgotado: passou de 1 s"
    assert [f for f, e in resultado.items() if e] == ["b"]
