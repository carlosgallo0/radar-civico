from datetime import date
from pathlib import Path

from pipeline import arquivos_do_mes as am

FIXTURES = Path(__file__).parent / "fixtures" / "arquivos_do_mes"
HOJE = date(2026, 12, 5)


def ler(nome: str) -> bytes:
    return (FIXTURES / nome).read_bytes()


class Cliente:
    """Responde por pedaço do endereço; o que não conhece falha, como página fora do ar."""

    def __init__(self, respostas: dict[str, bytes]):
        self.respostas = respostas
        self.pedidos: list[str] = []

    def obter(self, url: str) -> bytes:
        self.pedidos.append(url)
        for pedaco, resposta in self.respostas.items():
            if pedaco in url:
                return resposta
        raise ConnectionError(url)


def test_junta_so_os_links_do_drive_e_limpa_o_texto():
    links = am.links_do_drive(ler("caged.html").decode())
    assert links == [
        (
            "Tabelas.xlsx",
            "https://drive.google.com/drive/u/1/folders/1F89h6odTPGIGMb9eDiJKCute9W89QmqN",
        )
    ]


def test_filtro_deixa_so_as_planilhas_da_fjp():
    links = am.links_do_drive(ler("fjp_deficit.html").decode(), so=r"^Estimativas")
    assert links and all(texto.startswith("Estimativas") for texto, _ in links)
    assert all("docs.google.com/spreadsheets" in link for _, link in links)


def test_meses_para_tras_vira_o_ano():
    assert am.meses_para_tras(date(2027, 2, 5), 3) == [(2027, 1), (2026, 12), (2026, 11)]


def test_caged_procura_o_mes_mais_recente_que_respondeu():
    cliente = Cliente({"/2026/outubro/": ler("caged.html")})
    endereco, links = am.ler(cliente, am.PAGINAS[0], HOJE)
    assert "/2026/outubro/" in endereco
    assert [p.split("/novo-caged/")[1] for p in cliente.pedidos] == [
        "2026/novembro/pagina-inicial",
        "2026/outubro/pagina-inicial",
    ]
    assert len(links) == 1


def test_uma_pagina_fora_do_ar_nao_derruba_as_outras():
    cliente = Cliente(
        {"seguranca.mg": ler("sejusp_mulher.html"), "fjp.mg": ler("fjp_deficit.html")}
    )
    texto = am.texto_da_issue(cliente, HOJE)
    assert "A página não abriu ou mudou" in texto  # o Caged
    assert "### Violência contra a mulher" in texto
    assert texto.count("- [ ] [") >= 3
