"""Prepara a agenda cultural para o site: categoria, casa e período de cada evento."""

import re
import unicodedata
from datetime import date, timedelta
from typing import Any

# Formato e tipo vêm do endereço do evento no portal; o primeiro que combinar vale.
_FORMATOS = {
    "exposicao": "exposicoes", "salao": "exposicoes",
    "cinema": "cinema", "filmes": "cinema", "exibicao": "cinema",
    "teatro": "teatro", "espetaculo": "teatro", "circo": "teatro", "performance": "teatro",
    "temporada": "teatro",
    "show": "musica", "concerto": "musica", "sarau": "musica",
    "festa": "festas", "feira": "festas", "evento-de-rua": "festas",
    "oficina": "encontros", "curso": "encontros", "palestra": "encontros", "workshop": "encontros",
    "debate": "encontros", "mesa-de-conversa": "encontros", "mesa-de-debate": "encontros",
    "leitura": "encontros", "roda-de-leitura": "encontros", "seminario": "encontros",
}  # fmt: skip
_TIPOS = {
    "musica": "musica",
    "artes-cenicas": "teatro", "danca": "teatro", "comedia": "teatro", "opera": "teatro",
    "audiovisual": "cinema",
    "artes-visuais": "exposicoes", "artes-plasticas": "exposicoes", "fotografia": "exposicoes",
    "cultura-popular": "festas", "gastronomia": "festas", "lazer": "festas",
}  # fmt: skip
_MUSICA = re.compile(r"\b(?:shows?|samba|choro|forr[óo]|jazz|orquestra|coral|concerto)\b", re.I)

# O mesmo lugar aparece com vários nomes na agenda.
_CASAS = {
    "Palácio das Artes": r"Palácio das Artes|Grande Teatro Cemig|Humberto Mauro",
    "CCBB": r"\bCCBB\b|Centro Cultural Banco do Brasil",
    "Sala Minas Gerais": r"Sala Minas Gerais",
    "Sesc Palladium": r"Sesc Palladium",
    "Cine Theatro Brasil": r"Cine The?atro Brasil",
    "Centro Cultural Unimed-BH Minas": r"Unimed-BH Minas|Minas Tênis Clube",
    "Casa Fiat de Cultura": r"Casa Fiat",
    "MM Gerdau": r"MM Gerdau",
    "Cine Santa Tereza": r"Cine Santa Tereza",
    "Teatro Francisco Nunes": r"Francisco Nunes",
    "Teatro Marília": r"Teatro Marília",
    "Teatro Feluma": r"Teatro Feluma",
    "Clube de Jazz": r"Clube de Jazz",
}
_PREFIXO = re.compile(
    r"^(?:Shows?|Espetáculos?|Exposição|Teatro|Concerto|Cinema|Apresentação|Evento|Encontro|Musical"
    r"|Oficina|Palestra|Mostra)\s*:\s*",
    re.I,
)


def foto(payload: dict[str, Any]) -> dict[str, str | None]:
    """O cartaz, quando a página traz um."""
    return {"foto": payload.get("foto"), "credito": payload.get("foto_credito")}


def categoria(formato: str, tipo: str, titulo: str) -> str:
    if formato in _FORMATOS:
        return _FORMATOS[formato]
    if _MUSICA.search(titulo):
        return "musica"
    return _TIPOS.get(tipo, "encontros")


def casa(local: str, titulo: str = "") -> str | None:
    """O nome do lugar, sem o endereço. Às vezes só o título diz qual é."""
    for texto in (local, titulo):
        for nome, padrao in _CASAS.items():
            if re.search(padrao, texto, re.I):
                return nome
    nome = re.split(r"\n|\s[-–|]\s|: |, | fica na ", local.strip())[0].strip(" -–|,")
    return nome or None


def _chave(titulo: str) -> str:
    sem_acento = unicodedata.normalize("NFD", titulo.lower())
    return re.sub(r"[^a-z0-9]", "", sem_acento)


_CANCELADO = re.compile(r"\b(?:cancelad|adiad|suspens)[oa]s?\b", re.I)


def preparar_eventos(linhas: list[dict[str, Any]], hoje: date) -> list[dict[str, Any]]:
    """Só o que ainda não acabou, sem repetição, do mais próximo ao mais distante."""
    eventos: dict[tuple, dict[str, Any]] = {}
    for linha in linhas:
        e = linha["payload"]
        if e["fim"] < hoje.isoformat():
            continue
        titulo = _PREFIXO.sub("", e["titulo"])
        evento = {
            "titulo": titulo,
            "descricao": e["descricao"],
            "categoria": categoria(e["formato"], e["tipo"], e["titulo"]),
            "inicio": e["inicio"],
            "fim": e["fim"],
            "hora": e["hora"],
            "casa": casa(e["local"], titulo),
            "gratis": e["gratis"],
            "atencao": linha["sumiu"] or bool(_CANCELADO.search(e["titulo"])),
            "url": linha["url"],
            **foto(e),
        }
        chave = (_chave(titulo), e["inicio"])
        outro = eventos.get(chave)
        # Entre dois iguais, vale o que continua na agenda e, depois, o que vai até mais tarde.
        if not outro or (not evento["atencao"], evento["fim"]) > (
            not outro["atencao"],
            outro["fim"],
        ):
            eventos[chave] = evento
    return sorted(eventos.values(), key=_ordem)


def _ordem(e: dict[str, Any]) -> tuple:
    return (e["inicio"] or "", e["hora"] or "99", e["fim"] or "", e["titulo"])


def juntar_casas(
    eventos: list[dict[str, Any]], das_casas: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Acrescenta os eventos das casas que a agenda da cidade não trouxe."""
    novos = [e for e in das_casas if not any(_mesmo_evento(e, outro) for outro in eventos)]
    return sorted(eventos + novos, key=_ordem)


def _mesmo_evento(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """Mesma casa e mesmo dia, com a mesma hora ou um título dentro do outro."""
    if (a["casa"], a["inicio"]) != (b["casa"], b["inicio"]):
        return False
    um, outro = _chave(a["titulo"]), _chave(b["titulo"])
    return (a["hora"] is not None and a["hora"] == b["hora"]) or um in outro or outro in um


_CATEGORIAS_DO_PALACIO = {
    "musica": "musica", "concertos": "musica",
    "danca": "teatro", "teatro": "teatro", "opera": "teatro", "cefart_eventos": "teatro",
    "artes_visuais": "exposicoes", "cinema": "cinema",
}  # fmt: skip


def juntar_palacio(
    eventos: list[dict[str, Any]], linhas: list[dict[str, Any]], hoje: date
) -> list[dict[str, Any]]:
    """Acrescenta o que está na programação do Palácio e a agenda da cidade não trouxe."""
    visto = max((linha["payload"]["visto"] for linha in linhas), default="")
    if visto < (hoje - timedelta(days=7)).isoformat():
        return eventos
    conhecidos = [_chave(e["titulo"]) for e in eventos if e["casa"] == "Palácio das Artes"]
    novos = []
    for linha in linhas:
        p = linha["payload"]
        chave = _chave(p["titulo"])
        if p["visto"] != visto or any(c in chave or chave in c for c in conhecidos):
            continue
        tipos = (_CATEGORIAS_DO_PALACIO.get(c) for c in p["categorias"])
        novos.append(
            {
                "titulo": p["titulo"],
                "descricao": None,
                "categoria": next((t for t in tipos if t), "encontros"),
                "inicio": p.get("inicio"),
                "fim": p.get("fim"),
                "hora": p.get("hora"),
                "casa": "Palácio das Artes",
                "gratis": False,
                "atencao": False,
                "url": linha["url"],
                **foto(p),
            }
        )
    return sorted(
        eventos + novos,
        key=lambda e: (e["inicio"] or "", e["hora"] or "99", e["fim"] or "", e["titulo"]),
    )


CINEMAS_INDEPENDENTES = {"belas_artes": "Belas Artes", "cinema_minas": "Cinema do Minas"}


def juntar_filmes(
    filmes: list[dict[str, Any]], independentes: dict[str, list[dict[str, Any]]]
) -> list[dict[str, Any]]:
    """Um filme por linha, dizendo em quais cinemas independentes ele passa."""
    juntos = [{**f, "casas": []} for f in filmes]
    for casa_, dela in independentes.items():
        for filme in dela:
            igual = next((f for f in juntos if _mesmo_filme(f["titulo"], filme["titulo"])), None)
            if igual is None:
                juntos.append({**filme, "casas": [casa_]})
            elif casa_ not in igual["casas"]:
                igual["casas"].append(casa_)
                if not igual["foto"]:
                    igual |= {c: filme[c] for c in ("foto", "credito")}
    return sorted(juntos, key=lambda f: (f["estreia"] or "", _chave(f["titulo"])))


def _mesmo_filme(a: str, b: str) -> bool:
    """Ignora o subtítulo e o que está entre parênteses: "Shrek (Relançamento)" é "Shrek"."""
    um, outro = sorted((_chave(re.sub(r"\(.*?\)", "", t)) for t in (a, b)), key=len)
    return um == outro or (len(um) >= 7 and outro.startswith(um))


def preparar_filmes(linhas: list[dict[str, Any]], hoje: date) -> list[dict[str, Any]]:
    """Os da semana mais recente; nada, se a coleta parou há mais de duas semanas."""
    semana = max((linha["payload"]["semana"] for linha in linhas), default="")
    if semana < (hoje - timedelta(days=14)).isoformat():
        return []
    filmes = []
    for linha in linhas:
        f = linha["payload"]
        if f["semana"] != semana or linha["sumiu"]:
            continue
        futura = f["estreia"] and f["estreia"] > hoje.isoformat()
        filmes.append(
            {
                "titulo": f["titulo"],
                "genero": f["genero"].replace(" |", ",") if f["genero"] else None,
                "classificacao": f["classificacao"],
                "estreia": f["estreia"] if futura else None,
                "url": linha["url"],
                **foto(f),
            }
        )
    return sorted(filmes, key=lambda f: (f["estreia"] or "", _chave(f["titulo"])))
