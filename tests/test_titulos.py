import re

from pipeline import epicos, titulos
from tests.test_exportar import linha


def test_cada_titulo_e_curto_e_cada_epico_existe():
    tax = epicos.taxonomia()
    subtemas = {(s.epico, s.id) for s in tax.subtemas}
    ids = {e["id"] for e in tax.epicos}
    for (lugar, rotulo), escrito in titulos.ler().items():
        assert lugar in {"bh", "mg", "br"}, rotulo
        assert 0 < len(escrito["titulo"]) <= 70, rotulo
        for marca in escrito["epicos"]:
            epico, _, subtema = marca.partition("/")
            assert epico in ids, (rotulo, marca)
            assert not subtema or (epico, subtema) in subtemas, (rotulo, marca)


def test_nenhum_rotulo_repetido_no_arquivo():
    # O YAML guardaria só o último de dois rótulos iguais, sem avisar.
    texto = titulos.TITULOS.read_text(encoding="utf-8")
    linhas = re.findall(r"^  (.+?): \{titulo", texto, flags=re.M)
    assert len(linhas) == len(titulos.ler())


def test_aplicar_poe_o_titulo_e_troca_os_epicos():
    escritos = {
        ("bh", "Lei 1/2026"): {
            "titulo": "Curto",
            "epicos": ["direito_a_cidade/seguranca", "redes_humanas"],
        },
        ("bh", "Lei 2/2026"): {"titulo": "Sem épico", "epicos": []},
    }
    lei = {"lugar": "bh", "rotulo": "Lei 1/2026", "epicos": [{"epico": "ia_trabalho"}]}
    feito = titulos.aplicar(lei, escritos)
    assert feito["titulo"] == "Curto"
    assert feito["epicos"] == [
        {"epico": "direito_a_cidade", "peso": 1.0, "subtemas": {"seguranca": 1.0}},
        {"epico": "redes_humanas", "peso": 1.0, "subtemas": {}},
    ]
    assert titulos.aplicar({**lei, "rotulo": "Lei 2/2026"}, escritos)["epicos"] == []
    # Fora do arquivo: sem título, com os épicos das palavras-chave.
    fora = titulos.aplicar({**lei, "rotulo": "Lei 3/2026"}, escritos)
    assert fora["titulo"] is None and fora["epicos"] == lei["epicos"]


def test_a_exportacao_leva_o_titulo():
    from pipeline import exportar

    assert "titulo" in exportar.preparar_lei(linha())
