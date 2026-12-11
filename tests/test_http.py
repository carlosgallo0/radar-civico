import httpx
import pytest

from connectors.http import ClienteEducado, ColetaNaoPermitida


def cliente(rotas, vistos=None):
    def responder(requisicao):
        if vistos is not None:
            vistos.append(requisicao)
        resposta = rotas.get(requisicao.url.path, (404, ""))
        if isinstance(resposta, list):
            resposta = resposta.pop(0)
        codigo, corpo = resposta
        return httpx.Response(codigo, text=corpo)

    return ClienteEducado(
        contato="https://contato.example", transport=httpx.MockTransport(responder), pausa=0
    )


@pytest.fixture(autouse=True)
def sem_espera(monkeypatch):
    monkeypatch.setattr(ClienteEducado._requisitar.retry, "wait", lambda _: 0)


def test_identifica_se_com_contato():
    vistos = []
    cliente({"/feed": (200, "oi")}, vistos).obter("https://site.example/feed")
    assert vistos[-1].headers["User-Agent"] == "RadarCivico/0.1 (+https://contato.example)"


def test_sem_contato_nao_coleta(monkeypatch):
    monkeypatch.delenv("CONTATO_COLETA", raising=False)
    with pytest.raises(RuntimeError, match="CONTATO_COLETA"):
        ClienteEducado()


def test_obedece_ao_robots():
    vistos = []
    c = cliente({"/robots.txt": (200, "User-agent: *\nDisallow: /rss"), "/rss": (200, "x")}, vistos)
    with pytest.raises(ColetaNaoPermitida):
        c.obter("https://site.example/rss")
    assert [v.url.path for v in vistos] == ["/robots.txt"]


def test_robots_proibido_bloqueia_tudo():
    with pytest.raises(ColetaNaoPermitida):
        cliente({"/robots.txt": (403, ""), "/feed": (200, "x")}).obter("https://site.example/feed")


def test_tenta_de_novo_em_erro_passageiro():
    c = cliente({"/feed": [(503, ""), (200, "agora sim")]})
    assert c.obter("https://site.example/feed") == b"agora sim"


def test_erro_permanente_nao_insiste():
    vistos = []
    with pytest.raises(httpx.HTTPStatusError):
        cliente({"/feed": (410, "")}, vistos).obter("https://site.example/feed")
    assert len(vistos) == 2  # robots + uma tentativa


def test_espera_o_crawl_delay(monkeypatch):
    esperas = []
    monkeypatch.setattr("connectors.http.time.sleep", esperas.append)
    c = cliente({"/robots.txt": (200, "User-agent: *\nCrawl-delay: 10"), "/rss": (200, "x")})
    c.obter("https://site.example/rss")
    assert sum(esperas) == 10


def test_crawl_delay_longo_demais_nao_coleta():
    c = cliente({"/robots.txt": (200, "User-agent: *\nCrawl-delay: 3600"), "/rss": (200, "x")})
    with pytest.raises(ColetaNaoPermitida):
        c.obter("https://site.example/rss")


def test_consulta_envia_o_formulario_com_as_mesmas_regras():
    vistos = []
    rotas = {"/robots.txt": (200, "User-agent: *\nDisallow: /votar"), "/busca": (200, "achei")}
    c = cliente(rotas, vistos)
    assert c.consultar("https://site.example/busca", {"tipo": "lei"}) == b"achei"
    assert (vistos[-1].method, vistos[-1].content) == ("POST", b"tipo=lei")
    with pytest.raises(ColetaNaoPermitida):
        c.consultar("https://site.example/votar", {})
