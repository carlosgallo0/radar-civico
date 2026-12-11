import json
from datetime import UTC, datetime

import pytest

from connectors.almg import ConectorAlmg
from connectors.leis import RespostaInesperada

DESDE = datetime(2026, 12, 8, tzinfo=UTC)


class ClienteFalso:
    """Devolve o mesmo projeto ou norma, com a sigla que foi pedida."""

    def __init__(self, projetos, normas):
        self.projetos, self.normas = projetos, normas

    def obter(self, url):
        sigla = url.split("tipo=")[1].split("&")[0]
        corpo = json.loads(self.projetos if "/proposicoes/" in url else self.normas)
        for item in corpo["resultado"]["listaItem"]:
            item["siglaTipoProjeto" if "/proposicoes/" in url else "tipo"] = sigla
        return json.dumps(corpo).encode()


@pytest.fixture
def conector(fixture):
    return ConectorAlmg(
        "almg", ClienteFalso(fixture("almg_projetos.json"), fixture("almg_normas.json"))
    )


def por_sigla(conector):
    return {r.payload["sigla"]: r for r in conector.fetch(DESDE)}


def test_projeto(conector):
    raw = por_sigla(conector)["PL"]
    assert raw.payload["autores"][0] == {"nome": "Deputada Fulana de Teste", "partido": "PXX"}
    assert raw.payload["temas"] == ["Direitos Humanos", "Administração Pública"]
    [item] = conector.parse(raw)
    assert item.tipo == "proposicao"
    assert item.titulo == (
        "Projeto de lei 6.344/2026: Estabelece diretrizes de transparência de teste."
    )
    assert item.linha_fina == "O projeto cria um painel."
    assert item.url.endswith("/projetos-de-lei/texto/?tipo=PL&num=6344&ano=2026")
    assert item.publicado_em == datetime(2026, 12, 4, 15, tzinfo=UTC)


def test_lei(conector):
    raw = por_sigla(conector)["LEI"]
    assert "TEXTO INTEGRAL" not in str(raw.payload)
    [item] = conector.parse(raw)
    assert item.tipo == "lei"
    assert item.titulo == "Lei 26.108/2026: Dispõe sobre ações de teste."
    assert item.url.endswith("/legislacao-mineira/texto/LEI/26108/2026/")


def test_busca_todos_os_tipos(conector):
    assert set(por_sigla(conector)) == {"PL", "PLC", "PEC", "LEI", "LCP", "DEC"}


def test_mudanca_de_situacao_gera_raw_novo_para_o_mesmo_item(conector):
    antes = por_sigla(conector)["PL"]
    depois = antes.model_copy(update={"payload": {**antes.payload, "situacao": "Arquivado"}})
    assert antes.hash != depois.hash
    assert conector.parse(antes)[0].hash == conector.parse(depois)[0].hash


def test_lista_vazia_e_erro(fixture):
    vazio = b'{"resultado": {"erro": false, "listaItem": []}}'
    with pytest.raises(RespostaInesperada):
        ConectorAlmg("almg", ClienteFalso(vazio, vazio)).fetch(DESDE)
