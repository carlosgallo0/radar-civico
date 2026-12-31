"""Prepara a agenda cultural para o site: categoria, casa e período de cada evento."""

import re
import unicodedata
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import yaml

from pipeline import regioes

# Formato e tipo vêm do endereço do evento no portal; o primeiro que combinar vale.
_FORMATOS = {
    "exposicao": "exposicoes", "salao": "exposicoes",
    "cinema": "cinema", "filmes": "cinema",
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
    "Centro Cultural Unimed-BH Minas": r"Unimed[- ]BH Minas|Minas Tênis Clube",
    "Funarte MG": r"\bFunarte\b",
    "Casa Fiat de Cultura": r"Casa Fiat",
    "MM Gerdau": r"MM Gerdau",
    "Cine Santa Tereza": r"Cine Santa Tereza",
    "Teatro Francisco Nunes": r"Francisco Nunes",
    "Teatro Marília": r"Teatro Marília",
    "Teatro Feluma": r"Teatro Feluma",
    "Clube de Jazz": r"Clube de Jazz",
    "Sesiminas": r"\bSesiminas\b",
    "Parque Municipal": r"Renn[ée] Giannetti",
}
# O primeiro que combinar vale. Os nomes dos grupos ficam em site/src/lib/dados.ts.
_GRUPOS = {
    "cinemas": r"^Cine (?!The?atro)|^Cinema\b|Belas Artes",
    "rua": r"^(?:Rua|Av\.?|Avenida|Praça|Parque|Aglomerado|Alameda|Viaduto (?!das Artes))\b",
    "teatros": r"Teatro|Theatro|^Palácio das Artes$|Sala Minas Gerais|Sesc Palladium|Sesiminas"
    r"|Conservatório|Auditório",
    "museus": r"Museu|Galeria|Gerdau|Biblioteca|Palácio da Liberdade|Est[úu]dio"
    r"|Espaço do Conhecimento",
    "shows": r"\b(?:Jazz|Café|Bar|Gastrobar|Pub|Cervejaria|Lounge|Club|Clube|Hall|Rock|Arena"
    r"|Mineirinho|Minascentro|Expominas|Serraria|Distrital|Autêntica|Buri|Sapucaí|Buffet"
    r"|Recepções|Restaurante|Praia)\b",
    "centros": r"Centro|CCBB|Casa Fiat|Casa do Baile|Plug Minas|^Sesc\b|Viaduto das Artes|Cultura",
}
_ENDERECO = re.compile(r"^(?:Rua|Av\.?|Avenida|Alameda)\b", re.I)
# O endereço dentro do texto do lugar: do tipo da rua até o fim da linha.
_ENDERECO_NO_TEXTO = re.compile(
    r"\b(?:Rua|R\.|Avenida|Av\.|Alameda|Al\.|Praça|Rodovia|Travessa)\s[^\n|]+", re.I
)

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
    if _REVEILLON.search(titulo):
        return "festas"
    if _MUSICA.search(titulo):
        return "musica"
    return _TIPOS.get(tipo, "encontros")


def casa(local: str, titulo: str = "") -> str | None:
    """O nome do lugar, sem o endereço. Às vezes só o título diz qual é."""
    for texto in (local, titulo):
        for nome, padrao in _CASAS.items():
            if re.search(padrao, texto, re.I):
                return nome
    nome = re.split(r"\n|\s[-–—|]\s|: |, | fica na ", local.strip())[0].strip(" -–—|,")
    return nome or None


def endereco(local: str) -> str | None:
    """O endereço do primeiro lugar, para o mapa: "Rua da Bahia, 1201 - Centro"."""
    achado = _ENDERECO_NO_TEXTO.search(local)
    return achado.group(0).strip(" -–—|,.") if achado else None


def grupo_do_lugar(nome: str | None) -> str:
    achados = (g for g, padrao in _GRUPOS.items() if nome and re.search(padrao, nome, re.I))
    return next(achados, "outros")


def simplificar(titulo: str) -> str:
    sem_acento = unicodedata.normalize("NFD", titulo.lower())
    return re.sub(r"[^a-z0-9]", "", sem_acento)


def _palavras(titulo: str) -> tuple[str, ...]:
    """Para ver que "Turnê: Corrida 8" e "Corrida - Turnê 8" são a mesma coisa."""
    return tuple(sorted(filter(None, map(simplificar, re.split(r"[\W_]+", titulo)))))


_REVEILLON = re.compile(r"\br[ée]veillon\b", re.I)
_CANCELADO = re.compile(r"\b(?:cancelad|adiad|suspens)[oa]s?\b", re.I)
# "Entrada gratuita", "entrada franca", "show gratuito"; não "entrada gratuita para crianças".
_GRATIS = re.compile(
    r"\bentrada\s+(?:gratuita|franca)\b(?!\s+(?:para|até|a\s+partir|somente|só|apenas))"
    r"|\b(?:evento|show|espetáculo|apresentação|programação|sessão)\s+(?:é\s+)?gratuit[oa]\b",
    re.I,
)


def diz_que_e_gratis(texto: str | None) -> bool:
    """A casa marca o preço só no texto: "Beethoven, Brahms e Brasil • Entrada gratuita"."""
    return bool(texto and _GRATIS.search(texto))


def _so_da_virada(inicio: str, fim: str, hora: str | None, titulo: str) -> bool:
    """A festa de 31/12 que vira a noite é do dia 31: no dia 1º, já acabou."""
    dia = date.fromisoformat(inicio)
    if (dia.month, dia.day) != (12, 31) or fim != (dia + timedelta(days=1)).isoformat():
        return False
    return bool(_REVEILLON.search(titulo)) or (hora or "") >= "18:00"


def preparar_eventos(linhas: list[dict[str, Any]], hoje: date) -> list[dict[str, Any]]:
    """Só o que ainda não acabou, sem repetição, do mais próximo ao mais distante."""
    eventos: dict[tuple, dict[str, Any]] = {}
    for linha in linhas:
        e = linha["payload"]
        if e["fim"] < hoje.isoformat():
            continue
        titulo = _PREFIXO.sub("", e["titulo"])
        inicio, fim = e["inicio"], e["fim"]
        # Depois que começa, a agenda só diz "Hoje até…": vale o dia que ela dizia antes.
        comecou = linha.get("comecou")
        if inicio is None and comecou and comecou <= hoje.isoformat():
            inicio = comecou
        if inicio and _REVEILLON.search(titulo):
            fim = min(fim, (date.fromisoformat(inicio) + timedelta(days=1)).isoformat())
        if inicio and _so_da_virada(inicio, fim, e["hora"], titulo):
            fim = inicio
        evento = {
            "titulo": titulo,
            "descricao": e["descricao"],
            "categoria": categoria(e["formato"], e["tipo"], e["titulo"]),
            "inicio": inicio,
            "fim": fim,
            "hora": e["hora"],
            "dias": e.get("dias") or [],
            "casa": casa(e["local"], titulo),
            "endereco": endereco(e["local"]),
            "gratis": e["gratis"] or diz_que_e_gratis(e["descricao"]),
            "atencao": linha["sumiu"] or bool(_CANCELADO.search(e["titulo"])),
            "url": linha["url"],
            "ano": e.get("ano"),
            "titulo_original": e.get("titulo_original"),
            **foto(e),
            **regioes.para_o_site(regioes.territorios({**e, "titulo": titulo})),
        }
        chave = (_palavras(titulo), inicio)
        outro = eventos.get(chave)
        # Entre dois iguais, vale o que continua na agenda e, depois, o que vai até mais tarde.
        if not outro or (not evento["atencao"], evento["fim"]) > (
            not outro["atencao"],
            outro["fim"],
        ):
            eventos[chave] = evento
    sumidos = {linha["url"] for linha in linhas if linha["sumiu"]}
    no_ar = [e for e in eventos.values() if e["url"] not in sumidos]
    return sorted(
        (
            e
            for e in eventos.values()
            if e["url"] not in sumidos or not any(_trocou_de_pagina(e, outro) for outro in no_ar)
        ),
        key=_ordem,
    )


def _trocou_de_pagina(sumido: dict[str, Any], no_ar: dict[str, Any]) -> bool:
    """A fonte refez a página, às vezes com o nome mais completo: não é cancelamento.

    Exige dia, hora e lugar iguais, e um nome dentro do outro: na dúvida, o aviso fica."""
    campos = ("inicio", "hora", "casa")
    if not all(sumido[c] and sumido[c] == no_ar[c] for c in campos):
        return False
    um, outro = set(_palavras(sumido["titulo"])), set(_palavras(no_ar["titulo"]))
    return um <= outro or outro <= um


def _ordem(e: dict[str, Any]) -> tuple:
    return (e["inicio"] or "", e["hora"] or "99", e["fim"] or "", e["titulo"])


AGENDA_A_MAO = Path(__file__).parent.parent / "docs" / "agenda_a_mao.yaml"


def ler_a_mao(caminho: Path = AGENDA_A_MAO) -> list[dict[str, Any]]:
    """Os eventos que o dono conferiu e cadastrou à mão, como estão no arquivo."""
    return yaml.safe_load(caminho.read_text(encoding="utf-8")).get("eventos") or []


def eventos_a_mao(entradas: list[dict[str, Any]], hoje: date) -> list[dict[str, Any]]:
    """Os cadastrados à mão no formato da agenda, só os que ainda não passaram."""
    eventos = []
    for e in entradas:
        dia = str(e["data"])
        if dia < hoje.isoformat():
            continue
        eventos.append(
            {
                "titulo": e["titulo"],
                "descricao": e.get("descricao"),
                "categoria": e["categoria"],
                "inicio": dia,
                "fim": dia,
                "hora": e.get("hora"),
                "dias": [],
                "casa": e["casa"],
                "gratis": bool(e.get("gratis", False)),
                "atencao": False,
                "url": e["url"],
                "ano": None,
                "titulo_original": None,
                "foto": None,
                "credito": None,
                **regioes.para_o_site(regioes.territorios({"local": e["casa"]})),
            }
        )
    return sorted(eventos, key=_ordem)


def juntar_casas(
    eventos: list[dict[str, Any]], das_casas: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Acrescenta os eventos das casas que a agenda da cidade não trouxe.

    Na temporada que as duas trazem, a hora, os dias e o preço são os que a casa diz."""
    juntos, novos = list(eventos), []
    for e in das_casas:
        repetidos = [i for i, outro in enumerate(eventos) if _mesma_temporada(e, outro)]
        for i in repetidos if e["hora"] else []:
            juntos[i] = {
                **juntos[i],
                "inicio": juntos[i]["inicio"] or e["inicio"],
                **{campo: e[campo] for campo in ("hora", "dias", "gratis")},
            }
        if not repetidos and not any(_mesmo_evento(e, outro) for outro in eventos):
            novos.append(e)
    return sorted(juntos + novos, key=_ordem)


def _mesma_temporada(da_casa: dict[str, Any], outro: dict[str, Any]) -> bool:
    """Vários dias na mesma casa, com um nome dentro do outro. As agendas nem sempre concordam
    no começo da temporada: basta que os dias se cruzem."""
    if da_casa["casa"] != outro["casa"] or not da_casa["inicio"] or not outro["fim"]:
        return False
    if da_casa["fim"] <= da_casa["inicio"] or da_casa["inicio"] > outro["fim"]:
        return False
    if (outro["inicio"] or "") > da_casa["fim"]:
        return False
    um, dois = set(_palavras(da_casa["titulo"])), set(_palavras(outro["titulo"]))
    return um <= dois or dois <= um


def _mesmo_evento(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """Mesma casa e mesmo dia, com a mesma hora ou um título dentro do outro."""
    if not a["casa"] or (a["casa"], a["inicio"]) != (b["casa"], b["inicio"]):
        return False
    um, outro = simplificar(a["titulo"]), simplificar(b["titulo"])
    return (a["hora"] is not None and a["hora"] == b["hora"]) or um in outro or outro in um


def juntar_por_nome(
    eventos: list[dict[str, Any]], outros: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Acrescenta os do guia, dos centros e os licenciados que nenhuma agenda trouxe.

    Quando a agenda traz o mesmo, vale o dela, que tem descrição e página."""
    novos = [
        e
        for e in outros
        if not any(_mesmo_role(e, outro) or _mesmo_evento(e, outro) for outro in eventos)
    ]
    return sorted(eventos + novos, key=_ordem)


def preparar_centros(linhas: list[dict[str, Any]], hoje: date) -> list[dict[str, Any]]:
    """Um centro de cada vez: a mesma oficina, no mesmo dia, em dois centros são dois eventos."""
    por_centro: dict[str, list[dict[str, Any]]] = {}
    for linha in linhas:
        por_centro.setdefault(linha["url"].split("#")[0], []).append(linha)
    return [e for dele in por_centro.values() for e in preparar_eventos(dele, hoje)]


_ENFEITES = re.compile(
    r"\(.*?\)|\b(?:\d+[ªº°]?|blocos?|ensaio|aberto|edição|de|do|da|no|na)(?!\w)", re.I
)


def _mesmo_role(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """Um nome dentro do outro, em dias que se cruzam e na mesma região (se as duas se sabem).

    A região separa o Natal da Mineiridade da Praça da Liberdade do circuito dele no Barreiro."""
    if (a["inicio"] or "") > (b["fim"] or "9") or (b["inicio"] or "") > (a["fim"] or "9"):
        return False
    if a["regioes"] and b["regioes"] and not set(a["regioes"]) & set(b["regioes"]):
        return False
    um, outro = (simplificar(_ENFEITES.sub("", e["titulo"])) for e in (a, b))
    return min(len(um), len(outro)) >= 8 and (um in outro or outro in um)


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
    conhecidos = [simplificar(e["titulo"]) for e in eventos if e["casa"] == "Palácio das Artes"]
    novos = []
    for linha in linhas:
        p = linha["payload"]
        chave = simplificar(p["titulo"])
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
                "dias": [],
                "casa": "Palácio das Artes",
                "gratis": False,
                "atencao": False,
                "url": linha["url"],
                **foto(p),
                **regioes.para_o_site(regioes.territorios({}, "Palácio das Artes")),
            }
        )
    return sorted(
        eventos + novos,
        key=lambda e: (e["inicio"] or "", e["hora"] or "99", e["fim"] or "", e["titulo"]),
    )


_MESES = "janeiro|fevereiro|março|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro"
_PROGRAMACAO = re.compile(rf"\bprogramação\b.*\b(?:{_MESES})\b", re.I)
_PROGRAMACAO_DO_MES = re.compile(
    rf"\bprogramação\s+(?:de\s+)?(?:{_MESES})\b(?:\s*(?:de|/|[-–])?\s*\d{{4}})?", re.I
)
_CARNAVAL = re.compile(r"\b(?:carnaval|bloco|ensaio)", re.I)
_SEMANA = timedelta(days=7)


def secao(evento: dict[str, Any], hoje: date) -> str:
    """Em que parte da agenda o evento aparece; a regra está no ADR 0008."""
    if evento["categoria"] == "cinema":
        return "cinema"
    if _PROGRAMACAO.search(evento["titulo"]):
        return "programacao"
    if evento["categoria"] == "festas" and _CARNAVAL.search(evento["titulo"]):
        return "carnaval"
    inicio, fim = evento["inicio"], evento["fim"]
    if not inicio:
        return "cartaz"
    # Quem perde uma temporada hoje pode ver na semana que vem; antes da estreia, ela é uma data.
    longa = fim and date.fromisoformat(fim) - date.fromisoformat(inicio) >= _SEMANA
    return "cartaz" if longa and inicio <= hoje.isoformat() else "dia"


def organizar(eventos: list[dict[str, Any]], hoje: date) -> list[dict[str, Any]]:
    """Diz a seção e o grupo do lugar de cada evento."""
    prontos = []
    for evento in eventos:
        e = {**evento, "secao": secao(evento, hoje)}
        if e["secao"] == "programacao":
            nome = _PROGRAMACAO_DO_MES.sub("", e["titulo"]).strip(" -–|")
            if nome and nome != e["titulo"]:
                e["titulo"] = nome
                if e["casa"] and _ENDERECO.match(e["casa"]):
                    e["casa"] = nome
        prontos.append({**e, "grupo": grupo_do_lugar(e["casa"])})

    # Se o cinema já diz sessão por sessão, a programação do mês dele só repete.
    com_sessoes = {
        e["casa"]
        for e in prontos
        if e["secao"] == "cinema" and not _PROGRAMACAO.search(e["titulo"])
    }
    return [
        e
        for e in prontos
        if e["secao"] != "cinema"
        or e["casa"] not in com_sessoes
        or not _PROGRAMACAO.search(e["titulo"])
    ]


CINEMAS_INDEPENDENTES = {"belas_artes": "Belas Artes", "cinema_minas": "Cinema do Minas"}


def juntar_filmes(
    filmes: list[dict[str, Any]], independentes: dict[str, list[dict[str, Any]]]
) -> list[dict[str, Any]]:
    """Um filme por linha, dizendo em quais cinemas independentes ele passa."""
    juntos = [{**f, "casas": []} for f in filmes]
    for casa_, dela in independentes.items():
        for filme in dela:
            igual = next((f for f in juntos if mesmo_filme(f["titulo"], filme["titulo"])), None)
            if igual is None:
                juntos.append({**filme, "casas": [casa_]})
            elif casa_ not in igual["casas"]:
                igual["casas"].append(casa_)
                if not igual["foto"]:
                    igual |= {c: filme[c] for c in ("foto", "credito")}
    return sorted(juntos, key=lambda f: (f["estreia"] or "", simplificar(f["titulo"])))


def mesmo_filme(a: str, b: str) -> bool:
    """Ignora o subtítulo e o que está entre parênteses: "Shrek (Relançamento)" é "Shrek"."""
    um, outro = sorted((simplificar(re.sub(r"\(.*?\)", "", t)) for t in (a, b)), key=len)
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
                "ano": f.get("ano"),
                **foto(f),
            }
        )
    return sorted(filmes, key=lambda f: (f["estreia"] or "", simplificar(f["titulo"])))
