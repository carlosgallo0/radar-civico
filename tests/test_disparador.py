"""O disparador do Cloudflare: cada horário precisa ter uma rotina que exista e aceite o disparo."""

import re
import tomllib
from pathlib import Path

RAIZ = Path(__file__).parent.parent


def test_cada_horario_tem_uma_rotina():
    config = tomllib.loads((RAIZ / "disparador/wrangler.toml").read_text(encoding="utf-8"))
    codigo = (RAIZ / "disparador/worker.js").read_text(encoding="utf-8")
    rotinas = dict(re.findall(r"^  '(.+)': '(.+\.yml)',$", codigo, re.M))
    assert set(config["triggers"]["crons"]) == set(rotinas)
    for arquivo in rotinas.values():
        texto = (RAIZ / ".github/workflows" / arquivo).read_text(encoding="utf-8")
        assert "workflow_dispatch:" in texto
