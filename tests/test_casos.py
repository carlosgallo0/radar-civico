import re
from pathlib import Path

import pytest

from pipeline import casos


def test_os_casos_do_repertorio_sao_validos():
    lidos = casos.para_o_site()
    assert len(lidos) >= 10
    assert {c["epico"] for c in lidos} == {
        "direito_a_cidade",
        "saneamento_clima",
        "ia_trabalho",
        "orcamento_gestao",
        "redes_humanas",
    }
    assert all("\n" not in c["solucao"] for c in lidos)


def test_caso_com_subtema_de_outro_epico_e_recusado(tmp_path: Path):
    arquivo = tmp_path / "casos.yaml"
    arquivo.write_text(
        """
casos:
  - {id: x, cidade: A, pais: B, quando: "2000", titulo: T, problema: P, solucao: S,
     epico: redes_humanas, subtema: mobilidade, fonte: F, url: "https://a.b"}
""",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="subtema"):
        casos.ler(arquivo)


def test_resultado_sem_link_e_recusado(tmp_path: Path):
    arquivo = tmp_path / "casos.yaml"
    arquivo.write_text(
        """
casos:
  - {id: x, cidade: A, pais: B, quando: "2000", titulo: T, problema: P, solucao: S,
     epico: redes_humanas, fonte: F, url: "https://a.b", resultado: "caiu 10%"}
""",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="resultado"):
        casos.ler(arquivo)


def test_os_casos_citados_no_painel_existem():
    leitura = (casos.CASOS.parent.parent / "site/src/lib/leitura.ts").read_text("utf-8")
    citados = {
        c
        for lista in re.findall(r"casos: \[([^\]]+)\]", leitura)
        for c in re.findall(r"'(\w+)'", lista)
    }
    assert citados and citados <= {c["id"] for c in casos.para_o_site()}
