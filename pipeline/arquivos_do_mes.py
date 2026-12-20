"""Os arquivos que só existem no Google Drive, para o dono baixar à mão uma vez por mês.

O robots.txt do Google Drive fecha a porta ao robô, e a gente respeita. Mas as páginas dos órgãos
que apontam para lá são abertas: o robô lê essas páginas, junta os links do Drive e abre uma
issue atribuída ao dono, que o GitHub manda por e-mail. Ele baixa e arrasta os arquivos para um
comentário da própria issue (docs/epicos/indicadores.md, decisão 5).

Uso: python -m pipeline.arquivos_do_mes [--abrir]. Sem --abrir, só escreve o texto da issue.
"""

import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta, timezone
from html import unescape

from connectors.http import ClienteEducado

BRASILIA = timezone(timedelta(hours=-3))
ETIQUETA = "arquivos-do-mes"
MESES = (
    "janeiro fevereiro marco abril maio junho julho agosto setembro outubro novembro dezembro"
).split()
_LINK = re.compile(
    r'<a\b[^>]*?href="(https?://(?:drive|docs)\.google\.com/[^"]+)"[^>]*>(.*?)</a>', re.S | re.I
)


@dataclass
class Pagina:
    nome: str
    para_que: str
    # Algumas mudam de endereço todo mês: recebem o mês (ano, mês) e devolvem o endereço.
    endereco: str | Callable[[int, int], str]
    # Quantos meses para trás vale procurar, quando o endereço muda com o mês.
    meses: int = 1
    # Só os links cujo texto combina, quando a página tem muitos.
    so: str | None = None


def caged(ano: int, mes: int) -> str:
    return (
        "https://www.gov.br/trabalho-e-emprego/pt-br/acesso-a-informacao/acoes-e-programas/"
        "programas-projetos-acoes-obras-e-atividades/estatisticas-trabalho/novo-caged/"
        f"{ano}/{MESES[mes - 1]}/pagina-inicial"
    )


PAGINAS = [
    Pagina(
        "Novo Caged (Ministério do Trabalho)",
        "Vagas com carteira por cidade e setor (épico IA e trabalho). Baixe a tabela.",
        caged,
        meses=3,
    ),
    Pagina(
        "Violência contra a mulher (Sejusp)",
        "Casos por município (épico Direito à cidade, Segurança).",
        "https://www.seguranca.mg.gov.br/index.php/component/sppagebuilder/page/261",
    ),
    Pagina(
        "Déficit habitacional (Fundação João Pinheiro)",
        "Sai uma vez por ano; baixe só se a data for nova (épico Direito à cidade, Moradia).",
        "https://fjp.mg.gov.br/deficit-habitacional-no-brasil/",
        so=r"^Estimativas",
    ),
]


def links_do_drive(html: str, so: str | None = None) -> list[tuple[str, str]]:
    """(texto, endereço) de cada link para o Drive, sem repetir endereço."""
    vistos: dict[str, str] = {}
    for endereco, texto in _LINK.findall(html):
        endereco = unescape(endereco)
        # As tags somem sem deixar espaço: um <span> no meio da palavra não a parte em duas.
        texto = " ".join(unescape(re.sub(r"<[^>]+>", "", texto)).split()) or "arquivo"
        if so is None or re.search(so, texto):
            vistos.setdefault(endereco, texto)
    return [(texto, endereco) for endereco, texto in vistos.items()]


def meses_para_tras(hoje: date, quantos: int) -> list[tuple[int, int]]:
    """O mês anterior e os que vêm antes dele: o Caged sai no fim do mês seguinte."""
    ano, mes = hoje.year, hoje.month
    saida = []
    for _ in range(quantos):
        ano, mes = (ano - 1, 12) if mes == 1 else (ano, mes - 1)
        saida.append((ano, mes))
    return saida


def ler(cliente, pagina: Pagina, hoje: date) -> tuple[str, list[tuple[str, str]]]:
    """O endereço que respondeu com links e os links. Uma página fora do ar não para as outras."""
    if isinstance(pagina.endereco, str):
        candidatos = [pagina.endereco]
    else:
        candidatos = [pagina.endereco(a, m) for a, m in meses_para_tras(hoje, pagina.meses)]
    ultimo_erro = "nenhum link para o Drive"
    for endereco in candidatos:
        try:
            html = cliente.obter(endereco).decode("utf-8", "replace")
            links = links_do_drive(html, pagina.so)
        except Exception as erro:  # noqa: BLE001 — cada página é independente
            ultimo_erro = f"{type(erro).__name__}"
            continue
        if links:
            return endereco, links
    raise LookupError(f"{candidatos[0]}: {ultimo_erro}")


def texto_da_issue(cliente, hoje: date) -> str:
    partes = [
        "Arquivos que os órgãos só publicam no Google Drive, onde o robô não entra.",
        "",
        "1. Baixe cada um pelo link.",
        "2. Arraste os arquivos para um comentário desta issue.",
        "3. Feche a issue.",
        "",
    ]
    for pagina in PAGINAS:
        partes.append(f"### {pagina.nome}")
        partes.append(pagina.para_que)
        partes.append("")
        try:
            endereco, links = ler(cliente, pagina, hoje)
        except LookupError as erro:
            partes += [f"A página não abriu ou mudou ({erro}). Vale olhar à mão.", ""]
            continue
        partes += [f"- [ ] [{texto}]({link})" for texto, link in links]
        partes += ["", f"Página de origem: {endereco}", ""]
    return "\n".join(partes)


def main() -> int:
    hoje = datetime.now(UTC).astimezone(BRASILIA).date()
    texto = texto_da_issue(ClienteEducado(), hoje)
    if "--abrir" not in sys.argv:
        print(texto)
        return 0
    titulo = f"Arquivos do mês: {MESES[hoje.month - 1].replace('marco', 'março')} de {hoje.year}"
    dono = subprocess.run(
        ["gh", "repo", "view", "--json", "owner", "--jq", ".owner.login"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    subprocess.run(
        ["gh", "label", "create", ETIQUETA, "--color", "0b84a5", "--force"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["gh", "issue", "create", "--title", titulo, "--body", texto]
        + ["--label", ETIQUETA, "--assignee", dono],
        check=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
