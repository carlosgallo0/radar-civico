"""Reconhece, no título e na linha fina, os rios de BH que a notícia cita.

Os nomes vêm do cadastro da Prefeitura, por `site/src/lib/rios.json` (feito por
`pipeline.bacias`). O nome só vale depois de "córrego", "ribeirão" ou "rio": "córrego da Serra"
é rio, "Serra" é bairro. Das ocorrências, só as cheias: o homem que caiu no ribeirão é gente comum.
E fica de fora o que é de outra cidade, porque os nomes de córrego se repetem.
"""

import json
import re
from functools import cache
from pathlib import Path

from pipeline.epicos import normalizar

RIOS = Path(__file__).resolve().parent.parent / "site/src/lib/rios.json"
LAGOA = "lagoa-da-pampulha"
# Nomes que só existem aqui: valem mesmo quando a notícia é de Contagem ou de Sabará.
INCONFUNDIVEIS = {"arrudas", "velhas"}
# "Rio" só vale para estes: o "córrego São Francisco" é de BH, o "rio São Francisco" não.
CHAMADOS_DE_RIO = ("arrudas", "onca", "velhas")
# O comitê da bacia é uma organização: falar dele não é falar do rio.
_ORGANIZACAO = re.compile(
    r"\b(?:cbh|comite d[ae] bacia(?: hidrografica)?)(?: do)? rio das velhas\b"
)
_CHEIA = re.compile(r"\b(?:alag|inund|enchente|transbord|reservatorio|bacia de detencao)")
_ACIDENTE = re.compile(
    r"\b(?:corpos?|cadaver|resgat\w*|afog\w*|mort[oa]s?|morr\w*|cai|caiu|caem|capot\w*|feridos?)\b"
)
# A lagoa também é endereço de show e de corrida: só conta quando o assunto é a água dela.
_AGUA_DA_LAGOA = re.compile(
    r"\b(?:esgoto|polui|despolui|assore|desassore|dragag|saneamento|aguapes?|cianobacteria"
    r"|mau cheiro|mortandade|qualidade da agua|agua da lagoa|nivel da lagoa|limpeza da lagoa"
    r"|espelho d agua)"
)
# Avenidas feitas em cima ou na beira do rio: contam quando o assunto é cheia.
# Tereza Cristina, sem "avenida", é uma senadora.
AVENIDAS = {"vilarinho": "vilarinho", "(?:avenida|av) tereza cristina": "arrudas"}
_ARRUDAS = re.compile(r"\b(?:parque linear|rio|boulevard|bulevar|canal(?: do)?) arrudas?\b")


@cache
def _nomes(caminho: Path = RIOS) -> tuple[re.Pattern, dict[str, str]]:
    por_nome = {
        nome: rio["id"]
        for rio in json.loads(caminho.read_text(encoding="utf-8"))["rios"]
        for nome in rio["nomes"]
    }
    # Do maior para o menor: "Serra Verde" antes de "Serra".
    nomes = "|".join(re.escape(n) for n in sorted(por_nome, key=len, reverse=True))
    return (
        re.compile(
            rf"\b(?:(?:corregos?|ribeirao|ribeiroes) (?:d[aeo]s? )?({nomes})"
            rf"|rio (?:d[aeo]s? )?({'|'.join(CHAMADOS_DE_RIO)}))\b"
        ),
        por_nome,
    )


def da_noticia(
    titulo: str, linha_fina: str | None, lugar: str, tema: str | None = None
) -> list[str]:
    """Os ids dos rios citados, sem repetir, na ordem do texto."""
    if tema == "famosos" or lugar not in ("bh", "mg"):
        return []
    texto = _ORGANIZACAO.sub(" ", normalizar(f"{titulo} . {linha_fina or ''}"))
    cheia = _CHEIA.search(texto)
    if not cheia and (tema == "ocorrencias" or _ACIDENTE.search(texto)):
        return []
    padrao, por_nome = _nomes()
    achados = [por_nome[a or b] for a, b in padrao.findall(texto)]
    if _ARRUDAS.search(texto):
        achados.append("arrudas")
    if cheia:
        achados += [rio for avenida, rio in AVENIDAS.items() if re.search(rf"\b{avenida}\b", texto)]
    if "lagoa da pampulha" in texto and (cheia or _AGUA_DA_LAGOA.search(texto)):
        achados.append(LAGOA)
    if lugar != "bh":
        achados = [rio for rio in achados if rio in INCONFUNDIVEIS]
    return list(dict.fromkeys(achados))
