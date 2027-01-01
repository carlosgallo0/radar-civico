import os
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

import psycopg
import pytest

from connectors import siconfi

RAIZ = Path(__file__).parent.parent
FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixture():
    return lambda nome: (FIXTURES / nome).read_bytes()


@pytest.fixture
def em_dezembro(monkeypatch):
    """Fixa o dia do conector do Siconfi: a fixture é de 2026 e, sem isto, o teste quebra em 2027."""

    class Dezembro(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 10, 12, tzinfo=tz)

    monkeypatch.setattr(siconfi, "datetime", Dezembro)
    return Dezembro.now(UTC)


@pytest.fixture
def conn():
    """Banco de teste recém-criado, acessado como o usuário do pipeline (sujeito à RLS)."""
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL não definida")
    partes = urlsplit(url)
    # Este teste apaga o esquema: nunca deixar apontar para um banco de verdade.
    assert partes.hostname in ("localhost", "127.0.0.1"), "banco de teste precisa ser local"

    with psycopg.connect(url, autocommit=True) as admin:
        admin.execute("drop schema if exists civico cascade")
        for migracao in sorted((RAIZ / "supabase" / "migrations").glob("*.sql")):
            admin.execute(migracao.read_text(encoding="utf-8"))
        admin.execute("alter role civico_pipeline password 'teste'")

    with psycopg.connect(
        host=partes.hostname, port=partes.port, dbname=partes.path.lstrip("/"),
        user="civico_pipeline", password="teste", autocommit=True,
    ) as pipeline:  # fmt: skip
        yield pipeline
