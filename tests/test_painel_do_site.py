"""O painel do site (site/src/lib/painel.ts) usa os nomes dos subtemas da taxonomia.

Um nome velho não dá erro: o subtema some do site sem aviso, como aconteceu quando
"conjuntura" virou "macroeconomia" e seis números sumiram.
"""

import re
from pathlib import Path

import yaml

RAIZ = Path(__file__).parent.parent


def test_todo_subtema_do_painel_existe_na_taxonomia():
    taxonomia = yaml.safe_load((RAIZ / "docs/taxonomia.yaml").read_text("utf-8"))
    existem = {(e["id"], s["id"]) for e in taxonomia["epicos"] for s in e["subtemas"]}
    texto = (RAIZ / "site/src/lib/painel.ts").read_text("utf-8")
    desenho = texto.split("const desenho", 1)[1].split("\n};", 1)[0]
    no_painel = set()
    for epico, corpo in re.findall(r"^  (\w+): \{\n(.*?)^  \},", desenho, re.S | re.M):
        no_painel |= {(epico, s) for s in re.findall(r"^      (\w+): \[", corpo, re.M)}
    assert len(no_painel) >= 15
    assert no_painel == existem
