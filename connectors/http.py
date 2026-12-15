"""Cliente HTTP educado: identifica-se, obedece ao robots.txt e espera entre requisições.

Órgãos públicos seguem a Lei de Acesso à Informação, que manda permitir o acesso automatizado
por sistemas externos (Lei 12.527/2011, art. 8º, § 3º, III): neles, o robots.txt não proíbe, só
diz quanto esperar. O que a fonte recusa de fato (401, 403, conexão derrubada) continua recusado.
Ver docs/decisoes/0015-fontes-publicas-seguem-a-lai.md.
"""

import os
import time
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import httpx
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

NOME_DO_ROBO = "RadarCivico"
TAMANHO_MAXIMO = 10 * 1024 * 1024
ESPERA_MAXIMA = 60  # segundos

# Domínios que o registro.br só entrega a órgãos públicos, e órgãos públicos fora deles.
SUFIXOS_PUBLICOS = (".gov.br", ".leg.br", ".jus.br", ".mp.br", ".def.br")
OUTROS_PUBLICOS = {"ufmg.br"}


def eh_orgao_publico(url: str) -> bool:
    """Se a URL é de um órgão público brasileiro, sujeito à Lei de Acesso à Informação."""
    host = (urlsplit(url).hostname or "").lower()
    return host.endswith(SUFIXOS_PUBLICOS) or any(
        host == d or host.endswith(f".{d}") for d in OUTROS_PUBLICOS
    )


class ColetaNaoPermitida(Exception):
    """O robots.txt da fonte não permite coletar esta URL."""


def _vale_tentar_de_novo(erro: BaseException) -> bool:
    if isinstance(erro, httpx.HTTPStatusError):
        return erro.response.status_code == 429 or erro.response.status_code >= 500
    return isinstance(erro, httpx.TransportError)


class ClienteEducado:
    def __init__(
        self,
        contato: str | None = None,
        transport: httpx.BaseTransport | None = None,
        pausa: float = 2.0,
    ):
        contato = contato or os.environ.get("CONTATO_COLETA")
        if not contato:
            raise RuntimeError(
                "Defina CONTATO_COLETA: as fontes precisam saber como falar com quem coleta."
            )
        self._http = httpx.Client(
            headers={"User-Agent": f"{NOME_DO_ROBO}/0.1 (+{contato})"},
            # Fonte fora do ar: 10 s para atender; depois, 30 s para responder.
            timeout=httpx.Timeout(30, connect=10),
            follow_redirects=True,
            transport=transport,
        )
        self._pausa = pausa
        self._robots: dict[str, RobotFileParser] = {}

    def obter(
        self,
        url: str,
        cabecalhos: dict[str, str] | None = None,
        maximo: int = TAMANHO_MAXIMO,
    ) -> bytes:
        """`maximo` só sobe para arquivo de dados abertos que se sabe grande."""
        return self._pedir("GET", url, cabecalhos=cabecalhos, maximo=maximo)

    def consultar(self, url: str, campos: dict[str, str]) -> bytes:
        """Envia um formulário público de busca, com as mesmas regras de `obter`.

        Só para consultas: nunca para entrar numa conta, votar ou gravar algo na fonte.
        """
        return self._pedir("POST", url, campos)

    def _pedir(
        self,
        metodo: str,
        url: str,
        campos: dict[str, str] | None = None,
        cabecalhos: dict[str, str] | None = None,
        maximo: int = TAMANHO_MAXIMO,
    ) -> bytes:
        self._exigir_permissao(url)
        self._esperar_o_que_a_fonte_pede(url)
        resposta = self._requisitar(metodo, url, campos, cabecalhos)
        resposta.raise_for_status()
        if str(resposta.url) != url:
            self._exigir_permissao(str(resposta.url))
        if len(resposta.content) > maximo:
            raise ValueError(f"Resposta grande demais ({len(resposta.content)} bytes): {url}")
        return resposta.content

    @retry(
        retry=retry_if_exception(_vale_tentar_de_novo),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, max=20),
        reraise=True,
    )
    def _requisitar(
        self,
        metodo: str,
        url: str,
        campos: dict[str, str] | None = None,
        cabecalhos: dict[str, str] | None = None,
    ) -> httpx.Response:
        time.sleep(self._pausa)
        resposta = self._http.request(metodo, url, data=campos, headers=cabecalhos)
        if resposta.status_code == 429 or resposta.status_code >= 500:
            resposta.raise_for_status()
        return resposta

    def _robots_de(self, url: str) -> RobotFileParser:
        partes = urlsplit(url)
        origem = f"{partes.scheme}://{partes.netloc}"
        if origem not in self._robots:
            self._robots[origem] = self._ler_robots(origem)
        return self._robots[origem]

    def _esperar_o_que_a_fonte_pede(self, url: str) -> None:
        """Crawl-delay do robots.txt, além da pausa padrão."""
        pedido = float(self._robots_de(url).crawl_delay(NOME_DO_ROBO) or 0)
        if pedido > ESPERA_MAXIMA and eh_orgao_publico(url):
            pedido = ESPERA_MAXIMA  # a espera é cortesia; a lei não deixa virar proibição
        if pedido > ESPERA_MAXIMA:
            raise ColetaNaoPermitida(f"robots.txt pede {pedido:.0f} s entre acessos a {url}")
        if pedido > self._pausa:
            time.sleep(pedido - self._pausa)

    def _exigir_permissao(self, url: str) -> None:
        if eh_orgao_publico(url):
            return  # a LAI manda permitir; o robots.txt só regula a espera
        if not self._robots_de(url).can_fetch(NOME_DO_ROBO, url):
            raise ColetaNaoPermitida(f"robots.txt não permite coletar {url}")

    def _ler_robots(self, origem: str) -> RobotFileParser:
        robots = RobotFileParser()
        resposta = self._requisitar("GET", f"{origem}/robots.txt")
        if resposta.status_code in (401, 403):
            robots.disallow_all = True
        elif resposta.status_code >= 400:
            robots.allow_all = True
        else:
            robots.parse(resposta.text.splitlines())
        return robots
