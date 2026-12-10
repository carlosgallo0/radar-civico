import json
from datetime import datetime, timedelta

import pytest

from connectors.datas import MESES
from connectors.palacio_artes import (
    BRASILIA,
    ConectorPalacioArtes,
    ProgramacaoMudou,
    ler_programacao,
)

PAGINA = """
<article class="ecs-post-loop post-1 evento type-evento hentry categoria_evento-musica">
<div class="elementor post-1 evento type-evento hentry categoria_evento-musica">
<article class="post-2 evento hentry categoria_evento-destaque categoria_evento-outros">
<article class="post-3 evento hentry categoria_evento-artes_visuais categoria_evento-outros">
"""


class ClienteFalso:
    def __init__(self, pagina, eventos=()):
        self.pagina, self.eventos = pagina, eventos
        self.pedidos = []

    def obter(self, url):
        self.pedidos.append(url)
        return (self.pagina if url.endswith("/programacao/") else json.dumps(self.eventos)).encode()


def test_programacao_sem_repeticao_nem_avisos():
    assert ler_programacao(PAGINA) == {"1": ["musica"], "3": ["artes_visuais", "outros"]}


def test_fetch_e_parse():
    link = "https://fcs.mg.gov.br/evento/nas-ondas/"
    amanha = datetime.now(BRASILIA).date() + timedelta(days=1)
    texto = f"<p>Dia {amanha.day} de {list(MESES)[amanha.month - 1]}, às 20h</p>"
    evento = {
        "id": 1, "link": link,
        "title": {"rendered": "Ondas &#8211; R"}, "content": {"rendered": texto},
    }  # fmt: skip
    cliente = ClienteFalso(PAGINA, [evento])
    conector = ConectorPalacioArtes("palacio_artes", cliente)
    [raw] = conector.fetch(None)
    assert "include=1,3&" in cliente.pedidos[1]
    assert (raw.payload["titulo"], raw.payload["categorias"]) == ("Ondas – R", ["musica"])
    assert (raw.payload["inicio"], raw.payload["hora"]) == (amanha.isoformat(), "20:00")
    [item] = conector.parse(raw)
    assert (item.tipo, item.url, item.publicado_em) == ("evento", link, None)


@pytest.mark.parametrize("pagina", ["<p>oi</p>", PAGINA])
def test_sem_eventos_avisa(pagina):
    with pytest.raises(ProgramacaoMudou):
        ConectorPalacioArtes("palacio_artes", ClienteFalso(pagina)).fetch(None)
