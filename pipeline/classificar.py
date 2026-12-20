"""Decide, por palavras e pela seção do site, o eixo, o tema e a instância de cada notícia.

É uma aproximação até a IA assumir. A seção do próprio jornal vale mais que as palavras.
"""

import re
from typing import Any
from urllib.parse import urlsplit

from pipeline import etiquetas

# --- Mundo -------------------------------------------------------------------------------

# Estas fontes só falam do mundo: eixo, tema e idioma já vêm decididos.
MUNDIAIS = {
    "onu_news": ("politica", "onu", "pt"),
    "comissao_europeia": ("politica", "ue", "en"),
    "casa_branca": ("politica", "eua", "en"),
    "cgtn": ("politica", "china", "en"),
    "nytimes": ("politica", "noticias", "en"),  # o eixo vem de etiquetas.py
    "mercopress": ("politica", "mercosul", "en"),
    "art_newspaper": ("cultura", "artes", "en"),
    "unesco_patrimonio": ("cultura", "patrimonio", "en"),
}


def idioma(noticia: dict[str, Any]) -> str:
    return MUNDIAIS.get(noticia["source_id"], ("", "", "pt"))[2]


# --- Instância ---------------------------------------------------------------------------

# BH e o entorno contam como uma coisa só.
_BH = re.compile(
    r"\bP?BH\b|\bCMBH\b|\bBelo Horizonte\b|\bcapital mineira\b|\bPampulha\b|\bSavassi\b"
    r"|\bVenda Nova\b|\bPraça da Liberdade\b|\bMineirão\b|\bUFMG\b|\bDamião\b|\bRodoanel\b"
    r"|\bBetim\b|\bNova Lima\b|\bSabará\b|\bSanta Luzia\b|\bRibeirão das Neves\b|\bVespasiano\b"
    r"|\bLagoa Santa\b|\bIbirité\b|\bBrumadinho\b|\bPedro Leopoldo\b|\bCaeté\b"
    r"|\bArrudas\b|\bRibeirão do Onça\b|\bSerra do Curral\b"
    r"|\b(?:em|de|para|a) (?:Contagem|Confins)\b",
    re.IGNORECASE,
)
# Sem ignorar maiúsculas, "contagem" e "confins" pegariam palavras comuns.
_BH_COMUNS = re.compile(r"\b(?:em|de|para|a) (?:Contagem|Confins)\b")
_BH_NA_URL = re.compile(r"(?:^|[-/])(?:bh|belo-horizonte)(?:[-/]|$)")
_MG = re.compile(
    r"\bMG\b|\bMinas\b|\b[Mm]ineir[oa]s?\b|\bALMG\b|\bCemig\b|\bCopasa\b|\bGasmig\b|\bFiemg\b"
    r"|\bCleitinho\b|\bJuiz de Fora\b|\bUberlândia\b|\bMontes Claros\b|\bOuro Preto\b"
    r"|\bTeófilo Otoni\b"
)
_MG_NA_URL = re.compile(r"(?:^|[-/])(?:mg|minas-gerais)(?:[-/]|$)")
_MUNDO = re.compile(
    r"\bEUA\b|\bEstados Unidos\b|\bTrump\b|\bUcrânia\b|\bRússia\b|\bIsrael\b|\bGaza\b|\bONU\b"
    r"|\bUnião Europeia\b|\bArgentina\b|\bMilei\b|\bVenezuela\b|\bNobel\b|\bReino Unido\b"
)


def secao(url: str) -> str:
    return urlsplit(url).path.strip("/").split("/")[0]


def _fala_de_bh(texto: str) -> bool:
    achado = _BH.search(texto)
    if achado and re.search(r"contagem|confins", achado.group(), re.I):
        return bool(_BH_COMUNS.search(texto))
    return bool(achado)


def lugar(noticia: dict[str, Any]) -> str:
    """`bh`, `mg`, `br` ou `mundo`, pelo que a própria notícia diz; a fonte só desempata."""
    if noticia["source_id"] in MUNDIAIS:
        return "mundo"
    texto = f"{noticia['titulo']} {noticia['linha_fina'] or ''}"
    if noticia["source_id"] == "dw" and not _BRASIL.search(texto):
        return "mundo"
    url = noticia["url"].lower()
    if noticia["instancias"] == ["bh"] or _fala_de_bh(texto) or _BH_NA_URL.search(url):
        return "bh"
    if noticia["instancias"] == ["mg"] or _MG.search(texto) or _MG_NA_URL.search(url):
        return "mg"
    if secao(url) == "internacional":
        return "mundo"
    if secao(url) != "politica" and _MUNDO.search(noticia["titulo"]):
        return "mundo"
    return "br"


# --- Eixo e tema -------------------------------------------------------------------------


def _p(*palavras: str) -> re.Pattern:
    return re.compile(rf"\b(?:{'|'.join(palavras)})", re.IGNORECASE)


_POLITICA = _p(
    r"vereador", r"câmara (?:de bh|municipal|dos deputados)", r"prefeit[oa]\b", r"governador",
    r"damião\b", r"cleitinho\b", r"almg\b", r"assembleia\b", r"deputad", r"senador", r"senado\b",
    r"stf\b", r"stj\b", r"tse\b", r"tce\b", r"tcu\b", r"partido\b", r"psdb\b", r"pt\b", r"pl\b",
    r"avante\b", r"eleiç", r"eleitor", r"lula\b", r"bolsonaro", r"ministr[oa]\b", r"congresso\b",
    r"propag\b", r"liminar\b", r"plenário\b", r"projeto de lei", r"pec\b", r"cpi\b",
)  # fmt: skip
_CULTURA = _p(
    r"exposiç", r"mostra\b", r"museu", r"festival", r"shows?\b", r"espetáculo", r"teatro",
    r"cinema", r"filmes?\b", r"livros?\b", r"literat", r"músic", r"orquestra", r"carnaval",
    r"bloco em\b", r"samba\b", r"réveillon", r"virada (?:da|na|cultural)", r"natal\b",
    r"papai noel", r"patrimônio", r"feira cultural", r"restauração do", r"quebra-nozes",
    r"hq\b", r"poeta", r"poesia",
)  # fmt: skip
# Na seção de cultura, o que não fala de obra nem de arte costuma ser vida de famoso.
_OBRA = _p(
    r"exposiç", r"mostra\b", r"museu", r"festival", r"espetáculo", r"teatro", r"cinema",
    r"filmes?\b", r"livro", r"liter", r"músic", r"orquestra", r"carnaval", r"disco\b", r"álbum",
    r"streaming", r"ingressos", r"hq\b", r"artista", r"autor\b", r"poe", r"obra\b", r"clipes",
    r"série\b", r"mumia\b", r"prêmio", r"shows? em\b", r"quatro shows",
)  # fmt: skip

_OCORRENCIA = _p(
    r"pres[oa]s?\b", r"mort[oa]s?\b", r"mortes?\b", r"mata[rm]?\b", r"matou\b", r"morrem?\b",
    r"morreu", r"assassin", r"homicídi", r"feminicídi", r"esfaque", r"tiros?\b", r"tráfico",
    r"furt", r"roub", r"estupr", r"tortur", r"abuso infantil", r"foragid", r"suspeit[oa] de",
    r"agride", r"agrediu", r"executad", r"acidente", r"capota", r"engavetamento", r"atropelad",
    r"tomb(?:a|ou)\b", r"carretas?\b", r"incêndio", r"pega fogo", r"chamas\b", r"queda de torre",
    r"torre de", r"torre que", r"acidente da torre", r"desaba", r"corpo de", r"pitbull",
    r"cisterna", r"fratura", r"resgatad", r"é ameaçado", r"relata ameaça",
    r"polícia (?:civil )?indicia",
    r"interdita", r"interditada", r"br-\d+ (?:libera|é totalmente)", r"derruba", r"golpe do",
    r"sonegação", r"gaeco\b", r"homem (?:é|tem)\b",
    # tempo
    r"previsão do tempo", r"chuvas?\b", r"temporal", r"tempestade", r"granizo", r"onda de calor",
    r"calorão", r"alertas? vermelho", r"deslizamento", r"enchente", r"transbordamento",
)  # fmt: skip
_POLITICA_PUBLICA = _p(
    r"projeto", r"programa\b", r"campanha", r"lei\b", r"pl\b", r"pec\b", r"aprova", r"obras\b",
    r"preparar", r"ações\b", r"prevenção",
)  # fmt: skip

# A ordem importa: o primeiro que combinar vale.
TEMAS = {
    "obras": _p(
        r"obras?\b", r"construção", r"construtora", r"imóve", r"imobili", r"moradia", r"habitaç",
        r"licenciamento",
        r"revitaliz", r"rodoanel", r"loteamento", r"fachada", r"aluguel",
    ),
    "transporte": _p(
        r"ônibus", r"metrô", r"trânsito", r"tarifa", r"passage[mn]", r"br-\d+", r"aeroporto",
        r"rodovi", r"mobilidade", r"ipva", r"ciclovia", r"dnit\b", r"diesel", r"gasolina",
        r"app de transporte", r"motoristas",
    ),
    "saude": _p(
        r"saúde", r"hospita", r"vacina", r"dengue", r"covid", r"ubss?\b", r"médic", r"doença",
        r"câncer", r"maternidade", r"cannabis", r"nascimentos", r"adoecimento",
    ),
    "educacao": _p(
        r"escola", r"educa", r"estudante", r"universidade", r"ufmg\b", r"ufjf\b", r"unimontes",
        r"professor", r"enem\b", r"mec\b", r"olimpíada", r"ensino", r"simave", r"aluno",
    ),
    "ambiente": _p(
        r"meio ambiente", r"mineraç", r"minerador", r"sigma\b", r"el niño", r"biodivers",
        r"queimada", r"rio doce", r"carbono", r"florest", r"grutas", r"reservas particulares",
        r"ano mais quente", r"serra d[oa]", r"agrobiodivers", r"zoológico",
    ),
    "seguranca": _p(
        r"segurança", r"polícia", r"pmmg\b", r"câmeras", r"cabine rosa", r"guarda municipal",
        r"ataques a", r"crime",
    ),
    "economia": _p(
        r"empresa", r"indústri", r"fábrica", r"pib\b", r"inflação", r"selic", r"juros", r"dólar",
        r"bolsa\b", r"inss\b", r"salário", r"emprego", r"vagas\b", r"comércio", r"serviços",
        r"fiemg", r"fecomércio", r"cemig", r"gasmig", r"biometano", r"exporta", r"superávit",
        r"turis", r"icms", r"imposto", r"abono", r"caixa\b", r"gás do povo", r"café", r"vale\b",
        r"economia", r"negócio", r"tribut", r"consórcio", r"mercado", r"ouro\b",
    ),
}  # fmt: skip

_SECAO_POLITICA = {"politica", "justica", "legislacao"}
_SECAO_ECONOMIA = {
    "economia", "financas", "negocios", "agronegocio", "vagas", "turismo", "opiniao",
    "parceiros-do-futuro", "sindijori-mg",
}  # fmt: skip
_SECAO_TEMA = {"saude": "saude", "educacao": "educacao", "meio-ambiente": "ambiente"}


def _tema(titulo: str, padrao: str = "outros") -> str:
    return next((t for t, p in TEMAS.items() if p.search(titulo)), padrao)


# Explicam ou investigam, em vez de dar a notícia do dia.
ANALITICAS = {
    "nexo", "reporter_brasil", "agencia_publica",
    "the_conversation", "outras_palavras", "millenium",
}  # fmt: skip
CULTURAIS = {"rascunho", "arte_brasileiros", "scream_yell"}
# O mundo em português, que às vezes fala do Brasil.
_BRASIL = re.compile(r"\bBrasil|\bbrasileir|\bLula\b|\bBolsonaro\b", re.IGNORECASE)


def eixo_e_tema(noticia: dict[str, Any]) -> tuple[str, str]:
    """Um dos três eixos e, dentro dele, um tema. `ocorrencias` e `famosos` ficam recolhidos."""
    titulo, fonte, onde = noticia["titulo"], noticia["source_id"], secao(noticia["url"])
    if fonte == etiquetas.FONTE:
        return etiquetas.eixo_e_tema(noticia["url"], noticia.get("etiquetas") or [])
    if fonte in MUNDIAIS:
        eixo, tema, _ = MUNDIAIS[fonte]
        return eixo, tema
    if fonte == "cmbh_noticias":
        return "politica", "camara"
    if fonte == "metro_quadrado":
        return "economia", "obras"
    if fonte == "pbh_cultura":
        return "cultura", "noticias"
    if fonte in ("almg_noticias", "camara_noticias", "senado_noticias"):
        return "politica", "noticias"
    if fonte in CULTURAIS:
        return "cultura", "noticias"
    if fonte == "dw":
        if _OCORRENCIA.search(titulo):
            return "economia", "ocorrencias"
        return ("cultura", "noticias") if _CULTURA.search(titulo) else ("politica", "noticias")
    if fonte in ("fjp", "ibge_noticias"):
        return "economia", _tema(titulo, "economia")
    if fonte == "obs_mineracao":
        return "economia", "ambiente"
    if fonte in ("caos_planejado", "labcidade"):
        return "economia", _tema(titulo, "obras")
    if onde == "guia-bhaz":
        return "cultura", "noticias"
    if fonte in ANALITICAS:
        # O título costuma ser uma pergunta: quem diz o assunto é a linha fina. E, como elas
        # explicam em vez de noticiar, uma morte no título não é ocorrência.
        assunto = f"{titulo} {noticia['linha_fina'] or ''}"
        if _POLITICA.search(assunto):
            return "politica", "noticias"
        return ("cultura", "noticias") if _CULTURA.search(assunto) else ("economia", _tema(assunto))
    if fonte == "nexo_pp":
        tema = _tema(titulo)
        return ("politica", "noticias") if tema == "outros" else ("economia", tema)
    if fonte == "brazil_journal":
        return "economia", _tema(titulo, "economia")
    if onde in _SECAO_POLITICA and fonte != "diario_do_comercio":
        return "politica", "noticias"
    if onde == "carnaval":
        return "cultura", "noticias"
    if onde == "cultura":
        da_cidade = lugar(noticia) == "bh"
        return "cultura", "noticias" if da_cidade or _OBRA.search(titulo) else "famosos"
    if onde == "economia" and fonte != "diario_do_comercio":
        return "economia", _tema(titulo, "economia")
    if _OCORRENCIA.search(titulo) and not _POLITICA_PUBLICA.search(titulo):
        return "economia", "ocorrencias"
    if fonte == "o_fator":
        tema = _tema(titulo)
        so_negocio = tema in ("economia", "ambiente") and not _POLITICA.search(titulo)
        return ("economia", tema) if so_negocio else ("politica", "noticias")
    if onde in _SECAO_TEMA:
        return "economia", _SECAO_TEMA[onde]
    if _CULTURA.search(titulo):
        return "cultura", "noticias"
    if fonte == "diario_do_comercio":
        if _POLITICA.search(titulo) and onde not in _SECAO_ECONOMIA - {"economia"}:
            return "politica", "noticias"
        return "economia", _tema(titulo, "economia")
    if _POLITICA.search(titulo) and fonte != "agencia_minas":
        return "politica", "noticias"
    return "economia", _tema(titulo)


# --- Obras -------------------------------------------------------------------------------

# A ordem importa: "obra concluída" também fala de obra.
_ETAPAS = {
    "Em licitação": re.compile(r"\blicitaç|\bedital\b", re.I),
    "Concluída": re.compile(r"\bconclu[íi]|\bentreg|\binaugur|\bé revitalizad", re.I),
    "Em obra": re.compile(r"\binicia|\bcomeça|\betapa de obras|\bem andamento\b", re.I),
}


def etapa_da_obra(titulo: str) -> str | None:
    """Em que pé está, pelo título; `None` quando ele não diz."""
    return next((etapa for etapa, p in _ETAPAS.items() if p.search(titulo)), None)


# --- Leis --------------------------------------------------------------------------------

# Não mudam regra nenhuma: dão nome, data, título ou reconhecimento.
_HOMENAGEM = re.compile(
    r"^(?:Declara de utilidade pública|Dá (?:nova )?denominação|Denomina\b|Dá (?:o )?nome"
    r"|Altera a denominação"
    r"|Institui\b.{0,60}?\b(?:Dia|Semana|Mês|Medalha|Comenda|Prêmio|Mobilização)\b"
    r"|Inscreve o nome|Inclui\b.*\b(?:Calendário|Livro dos Heróis)"
    r"|Reconhece (?:como de relevante|.*\b(?:manifestação da cultura|patrimônio|título)\b)"
    r"|Declara (?:patrimônio|como patrimônio|.*\bpatron[oa]\b)"
    r"|(?:Concede|Confere)\b.*\btítulo\b)"
    r"|^Altera\b.*\binstitui datas comemorativas\b",
    re.IGNORECASE,
)
# Atos que valem para um caso só, ou que só mexem em verbas e cargos do próprio governo.
_ROTINA = re.compile(
    r"\bautoriza o Poder Executivo a (?:doar|ceder|permutar|alienar|reverter)\b|\bdesafetação\b"
    r"|\breversão do imóvel\b|^abre\b.*\bcréditos?\b|\babre crédito\b"
    r"|\bpara (?:fins de )?desapropriação\b"
    r"|\b(?:quantitativo|distribuição)\b.*\bcargos de provimento em comissão\b"
    r"|\bquadro demonstrativo dos cargos\b",
    re.IGNORECASE,
)

# Para os textos que a casa publica sem tema. Os nomes são os que a Câmara dos Deputados usa.
TEMAS_DAS_LEIS = {
    "Saúde": _p(
        r"saúde", r"hospita", r"medicament", r"vacina", r"doença", r"câncer", r"médic", r"pacient",
        r"sus\b", r"enferm", r"farmác",
    ),
    "Educação": _p(
        r"educação", r"educacion", r"escola", r"ensino", r"estudant", r"universi", r"professor",
        r"aluno", r"creche",
    ),
    "Meio Ambiente e Desenvolvimento Sustentável": _p(
        r"ambienta", r"meio ambiente", r"florest", r"climátic", r"resíduo", r"animai?s\b", r"fauna",
        r"área verde", r"ecológic", r"sustentáve", r"reciclag", r"saneamento",
    ),
    "Viação, Transporte e Mobilidade": _p(
        r"trânsito", r"transporte", r"rodovi", r"ferrovi", r"veículo", r"mobilidade", r"aére",
        r"aeroport", r"ônibus", r"motociclist", r"ciclovia",
    ),
    "Direito Penal e Processual Penal": _p(r"código penal", r"crime", r"penal\b", r"pena\b"),
    "Defesa e Segurança": _p(
        r"segurança (?:pública|das|nas)", r"polici", r"polícia", r"arma de fogo",
        r"guarda (?:civil )?municipal", r"bombeiro", r"defesa civil",
    ),
    "Direitos Humanos e Minorias": _p(
        r"mulher", r"criança", r"adolescent", r"idos[oa]", r"deficiência", r"racia", r"racismo",
        r"indígena", r"quilombol", r"autis", r"direitos humanos", r"população (?:lgbt|em situação)",
    ),
    "Trabalho e Emprego": _p(
        r"trabalho", r"trabalhador", r"trabalhista", r"emprego", r"salári", r"fgts\b", r"aprendiz",
        r"licença-", r"servidor",
    ),
    "Finanças Públicas e Orçamento": _p(
        r"tribut", r"impost", r"orçament", r"créditos?\b", r"fisca(?:l|is)\b", r"icms\b", r"iptu\b",
        r"issqn\b", r"fundo (?:nacional|municipal|especial)", r"declaração eletrônica",
    ),
    "Previdência e Assistência Social": _p(
        r"previdênc", r"previdenci", r"assistência social", r"benefício de prestação", r"inss\b",
        r"aposentad", r"vulnerabilidade social",
    ),
    "Arte, Cultura e Religião": _p(
        r"cultur", r"patrimônio (?:cultural|histórico|imaterial|artístico)", r"museu", r"religi",
        r"músic", r"artístic", r"artes\b",
    ),
    "Cidades e Desenvolvimento Urbano": _p(
        r"urban", r"moradia", r"habitaç", r"habitacion", r"edifica", r"imóve", r"loteament",
        r"plano diretor", r"uso do solo", r"próprio público", r"logradouro",
    ),
    "Administração Pública": _p(
        r"administração (?:pública|direta|indireta)", r"cargos?\b", r"concurso", r"licitaç",
        r"autarquia", r"estrutura regimental", r"organização administrativa", r"contratos? públic",
    ),
    "Direito e Defesa do Consumidor": _p(r"consumidor"),
    "Agricultura, Pecuária, Pesca e Extrativismo": _p(
        r"agrícola", r"agropecuári", r"agricult", r"rura(?:l|is)\b", r"pesca\b", r"pecuári",
    ),
    "Energia, Recursos Hídricos e Minerais": _p(
        r"energia", r"energétic", r"elétric", r"minera", r"petróleo", r"recursos hídricos",
        r"gás\b",
    ),
    "Comunicações": _p(
        r"telecomunicaç", r"internet", r"radiodifusão", r"redes? socia", r"digita(?:l|is)\b",
    ),
    "Esporte e Lazer": _p(r"esport", r"desport", r"futebol", r"lazer"),
    "Turismo": _p(r"turis"),
    "Economia": _p(r"econom", r"empresa", r"comérci", r"indústri", r"empreended"),
}  # fmt: skip


def temas_da_lei(texto: str) -> list[str]:
    """Os assuntos de uma lei, pelas palavras que aparecem nela."""
    return [tema for tema, palavras in TEMAS_DAS_LEIS.items() if palavras.search(texto)]


def natureza(ementa: str) -> str:
    """`homenagem`, `rotina` ou `regra`: todo texto cai em exatamente um."""
    # A rotina vem antes: desapropriar também começa por "declara de utilidade pública".
    if _ROTINA.search(ementa):
        return "rotina"
    return "homenagem" if _HOMENAGEM.search(ementa) else "regra"
