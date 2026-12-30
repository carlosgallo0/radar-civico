"""Relatório de cobertura dos épicos: quantos itens caem em cada um e o que fica sem épico.

Lê o radar.json (não o banco) e refaz a marcação com a taxonomia atual, para medir uma mudança
nas palavras-chave antes de publicá-la:

    uv run python -m pipeline.cobertura [caminho/do/radar.json] [--saida arquivo.md]
"""

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from pipeline import epicos, regioes
from pipeline.exportar import DESTINO

# Fora desta faixa, a lista de épicos está desequilibrada (mapa de ideias, 12/12/2026).
POUCO, DEMAIS = 0.05, 0.40
AMOSTRA_SEM_EPICO = 20


def itens(dados: dict[str, Any]) -> list[dict[str, Any]]:
    """Notícias e leis, cada uma com os épicos refeitos e um rótulo de onde veio."""
    noticias = []
    for n in dados.get("noticias", []):
        tema = n.get("tema", "")
        marcados = epicos.da_noticia(n["titulo"], n.get("linha_fina"), tema)
        # Crime e acidente não contam; o tempo, que vem no mesmo tema, conta quando cai em Clima.
        if tema in epicos.SEM_EPICO or (tema in epicos.SO_SANEAMENTO_E_CLIMA and not marcados):
            continue
        noticias.append(
            {
                "tipo": "notícia",
                "titulo": n["titulo"],
                "lugar": n["lugar"],
                "eixo": n["eixo"],
                "epicos": marcados,
            }
        )
    leis = [
        {
            "tipo": "lei",
            "titulo": lei["ementa"],
            "lugar": lei["lugar"],
            "eixo": "politica",
            "epicos": epicos.marcar(lei["ementa"]),
        }
        for lei in dados.get("leis", [])
        if lei.get("natureza") != "homenagem"
    ]
    return noticias + leis


def _pct(parte: int, todo: int) -> str:
    return f"{100 * parte / todo:.0f}%" if todo else "–"


def relatorio(dados: dict[str, Any], tax: epicos.Taxonomia | None = None) -> str:
    tax = tax or epicos.taxonomia()
    todos = itens(dados)
    total = len(todos)
    forte, fraco = Counter(), Counter()  # pelo título; só pela linha fina
    sub_forte, sub_fraco = Counter(), Counter()
    por_eixo: Counter[tuple[str, str]] = Counter()
    por_lugar: Counter[tuple[str, str]] = Counter()
    for item in todos:
        for e in item["epicos"]:
            (forte if e["peso"] == epicos.PESO_TITULO else fraco)[e["epico"]] += 1
            por_eixo[e["epico"], item["eixo"]] += 1
            por_lugar[e["epico"], item["lugar"]] += 1
            for sub, peso in e["subtemas"].items():
                (sub_forte if peso == epicos.PESO_TITULO else sub_fraco)[sub] += 1
    sem = [i for i in todos if not i["epicos"]]

    linhas = [
        "# Cobertura dos épicos",
        "",
        f"Radar de {dados.get('atualizado_em', '?')[:16]}: {total} itens "
        f"({sum(i['tipo'] == 'notícia' for i in todos)} notícias e "
        f"{sum(i['tipo'] == 'lei' for i in todos)} projetos e leis). "
        "Ficam de fora famosos, homenagens, crimes e acidentes; o tempo (chuva, calor) "
        "conta para Saneamento e clima.",
        "",
        f"**Com ao menos um épico:** {total - len(sem)} ({_pct(total - len(sem), total)}). "
        f"**Sem épico:** {len(sem)} ({_pct(len(sem), total)}).",
        "",
        "## Por épico",
        "",
        "Pelo título conta peso 1; só pela linha fina, peso 0,5.",
        "",
        "| Épico | Pelo título | Só linha fina | Total | % dos itens | Aviso |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for e in tax.epicos:
        n = forte[e["id"]] + fraco[e["id"]]
        aviso = "pouco" if n < POUCO * total else "demais" if n > DEMAIS * total else ""
        celulas = [e["nome"], forte[e["id"]], fraco[e["id"]], n, _pct(n, total), aviso]
        linhas.append("| " + " | ".join(map(str, celulas)) + " |")

    linhas += ["", "## Por subtema", "", "| Épico | Subtema | Pelo título | Só linha fina |"]
    linhas.append("| --- | --- | ---: | ---: |")
    for e in tax.epicos:
        for s in e["subtemas"]:
            nome = s["nome"] + (" (provisório)" if s.get("provisorio") else "")
            linhas.append(f"| {e['nome']} | {nome} | {sub_forte[s['id']]} | {sub_fraco[s['id']]} |")

    eixos = [x["id"] for x in tax.eixos]
    lugares = ["bh", "mg", "br", "mundo"]
    linhas += ["", "## Épico × eixo", "", "| Épico | " + " | ".join(eixos) + " |"]
    linhas.append("| --- |" + " ---: |" * len(eixos))
    for e in tax.epicos:
        linhas.append(
            f"| {e['nome']} | " + " | ".join(str(por_eixo[e["id"], x]) for x in eixos) + " |"
        )
    linhas += ["", "## Épico × instância", "", "| Épico | " + " | ".join(lugares) + " |"]
    linhas.append("| --- |" + " ---: |" * len(lugares))
    for e in tax.epicos:
        linhas.append(
            f"| {e['nome']} | " + " | ".join(str(por_lugar[e["id"], x]) for x in lugares) + " |"
        )

    sem_por_lugar = Counter(i["lugar"] for i in sem)
    linhas += [
        "",
        "## Sem épico",
        "",
        "Por instância: " + ", ".join(f"{x} {sem_por_lugar[x]}" for x in lugares) + ".",
        "Épico não precisa cobrir tudo: política partidária e o Mundo ficam de fora com "
        "frequência.",
        "",
        f"Amostra (até {AMOSTRA_SEM_EPICO}, de BH+, Minas e Brasil):",
        "",
    ]
    linhas += [
        f"- {i['lugar']} · {i['tipo']} · {i['titulo']}"
        for i in [i for i in sem if i["lugar"] != "mundo"][:AMOSTRA_SEM_EPICO]
    ]
    linhas += ["", "## Rolês por região", "", regioes.relatorio(dados.get("eventos", []))]
    return "\n".join(linhas) + "\n"


def main() -> None:
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument("radar", nargs="?", type=Path, default=DESTINO)
    args.add_argument("--saida", type=Path, help="grava o relatório em Markdown neste arquivo")
    opcoes = args.parse_args()
    texto = relatorio(json.loads(opcoes.radar.read_text(encoding="utf-8")))
    if opcoes.saida:
        opcoes.saida.write_text(texto, encoding="utf-8", newline="\n")
    print(texto)


if __name__ == "__main__":
    main()
