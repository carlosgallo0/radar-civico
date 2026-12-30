"""Eventos com licença da Prefeitura de BH: samba na praça, feira, rua de lazer, circo.

É a camada "Eventos Autorizados" do BHMap, aberta: diz o nome, o dia, a hora, o endereço e o ponto
no mapa. Cobre os bairros que quase não aparecem na agenda do Portal, mas é o cadastro da licença,
não uma agenda. O nome vem como o organizador escreveu, sem programação nem preço, e no meio há
corrida, festa de família, ato político e culto.

Só passa o que é claramente um rolê aberto (`classificar`). O resto não é guardado: festa
particular traz nome de gente comum.
"""

import json
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote

from connectors.base import Item, RawItem
from connectors.feeds import texto_limpo
from connectors.http import ClienteEducado

BRASILIA = timezone(timedelta(hours=-3))
CAMADA = (
    "https://geoservicos.pbh.gov.br/geoserver/wfs?service=WFS&version=1.0.0&request=GetFeature"
    "&typeName=ide_bhgeo:EVENTOS_AUTORIZADOS&maxFeatures=2000&outputFormat=application%2Fjson"
    "&CQL_FILTER={}"
)
# A licença não tem página: o link abre o mapa da Prefeitura no lugar do evento.
MAPA = (
    "https://bhmap.pbh.gov.br/v2/mapa/idebhgeo#zoom=7&lat={y:.0f}&lon={x:.0f}&baselayer=base"
    "&layers=eventos_autorizados&licenca={licenca}"
)
AUTORIZADO = "Evento autorizado"
DESCRICAO = (
    "Autorizado pela Prefeitura. A licença não diz a programação nem o preço: confira antes."
)

# Nada disto é um rolê aberto, mesmo com "festival" ou "samba" no nome.
_FORA = re.compile(
    # esporte
    r"\b(?:corridas?|corre|run|volta|maratona|caminhada|caominhada|marcha|passeio|treinao|pedal"
    r"|desafio|challenge|carreata|campeonato|torcida|robotica|\d+k|circuito (?:de saude|das"
    r" estacoes|do fogo|de corridas))\b"
    # festa de família, de turma ou de empresa
    r"|\b(?:aniversario|confraternizacao|formatura|casamento|batismo|calouros|resenha|amigos"
    r"|criancas?|churras\w*|escol\w+|emei|colegio|condominio|corporativo|inauguracao|enem"
    r"|solidari\w+|beneficente|premios|empreendedora|feijoada|infantil)\b"
    # política e religião
    r"|\b(?:vereador\w*|deputad\w+|camara|partido|sindicato|oab|evangel\w+|cruzada|missa|novena"
    r"|padroeir\w+|igreja|jesus|cristo|espirita|gospel|louvor|culto|biblia)\b"
)
_CIRCO = r"circo|circus|cirque"
# (o que procurar no nome, formato, tipo), nas palavras do Portal BH. O primeiro que combinar vale.
_ROLES = [
    (re.compile(rf"\b(?:{padrao})\b"), formato, tipo)
    for padrao, formato, tipo in (
        (_CIRCO, "circo", "artes-cenicas"),
        (r"carna\w*|blocos?|foli\w+", "evento-de-rua", "cultura-popular"),
        (
            r"samba|pagode|choro|forro|rock|blues|jazz|reggae|hip hop|rap|mcs|slam|seresta|baile"
            r"|music\w+|cantata|coral",
            "show",
            "musica",
        ),
        (r"teatro", "teatro", "artes-cenicas"),
        (r"exposicao", "exposicao", "artes-visuais"),
        (r"feiras?|mercado", "feira", "gastronomia"),
        (
            r"rua de lazer|lazer|festival|festa junina|junina|julina|arraia\w*|quermesse|cinema"
            r"|mostra|cultura\w*|artes?|mural|natal|oktoberfest|gastro\w*|sabor\w*|comida"
            r"|cerve\w+|carros antigos|virada|congad\w*|\w*ilombo|literari\w+|rolima|praca viva",
            "evento-de-rua",
            "lazer",
        ),
    )
]
# Em imóvel particular quase tudo é festa fechada ou boate: só o que é aberto por natureza.
_ABERTO = re.compile(rf"\b(?:{_CIRCO}|festival|feira)\b")
# Nome que não diz nada a quem lê a agenda.
_VAGO = re.compile(r"(?:evento|festa|natal|festival|projeto|cultural|grande baile|\d+| )+")
# Nome que só diz o gênero: o bairro ajuda a saber qual é.
_CURTO = 3

_VIAS = {"PRACA": "Praça", "RUA DE PEDESTRE": "Rua", "VIA DE PEDESTRE": "Via"}
_MINUSCULAS = {"a", "à", "ao", "as", "com", "da", "das", "de", "do", "dos", "e", "em", "na", "nas",
               "no", "nos", "o", "os", "para", "por"}  # fmt: skip
_SIGLAS = {"BH", "MG", "MC", "MCS", "DJ", "DJS", "CDL", "UFMG", "SESC", "SESI", "CAC", "JK", "II",
           "III"}  # fmt: skip
# O cadastro vem sem acento; só o que aparece muito.
_ACENTOS = {
    "amelia": "Amélia", "antonio": "Antônio", "eustaquio": "Eustáquio", "gastronomica":
    "Gastronômica", "gastronomico": "Gastronômico", "jatoba": "Jatobá", "joao": "João",
    "jose": "José", "lindeia": "Lindéia", "musica": "Música", "negrao": "Negrão",
    "otacilio": "Otacílio", "sabado": "Sábado", "santissima": "Santíssima", "sao": "São",
    "tipica": "Típica", "ultimo": "Último",
}  # fmt: skip


class CamadaMudou(Exception):
    """A camada respondeu, mas vazia ou sem os campos de sempre."""


class ConectorEventosLicenciados:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: interessa o que ainda vai acontecer.
        hoje = datetime.now(BRASILIA).date()
        filtro = f"DATA_HORA_INICIO_DT>='{hoje}' OR DATA_HORA_FIM_DT>='{hoje}'"
        licencas = json.loads(self._cliente.obter(CAMADA.format(quote(filtro))))["features"]
        # Os pedidos em análise vêm junto: sempre há dezenas. Nenhum é sinal de que algo mudou.
        if not licencas:
            raise CamadaMudou("Nenhuma licença daqui para a frente")
        eventos = [e for licenca in licencas if (e := ler_licenca(licenca, hoje))]
        return [RawItem(source_id=self.name, url=e.pop("url"), payload=e) for e in eventos]

    def parse(self, raw: RawItem) -> list[Item]:
        return [
            Item(
                source_id=raw.source_id,
                tipo="evento",
                titulo=raw.payload["titulo"],
                linha_fina=raw.payload["descricao"],
                url=raw.url,
            )
        ]


def normalizar(texto: str) -> str:
    """Minúsculas, sem acento, só letras e números separados por um espaço."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", sem_acento.lower()).split())


def classificar(nome: str, local: str) -> tuple[str, str] | None:
    """O formato e o tipo, ou nada quando não é um rolê aberto a todos."""
    texto = normalizar(nome)
    if _FORA.search(texto) or _VAGO.fullmatch(texto):
        return None
    if set(local.split(", ")) == {"Imóveis privados"} and not _ABERTO.search(texto):
        return None
    return next(((f, t) for padrao, f, t in _ROLES if padrao.search(texto)), None)


def ler_licenca(licenca: dict, hoje: date) -> dict | None:
    p, ponto = licenca["properties"], licenca.get("geometry")
    if p["SITUACAO_LICENCA_PUBLICO"] != AUTORIZADO or not ponto:
        return None
    tipos = classificar(p["NOME_EVENTO"], p["LOCALIDADE_EVENTO"] or "")
    if not tipos:
        return None
    inicio = datetime.strptime(p["DATA_HORA_INICIO"], "%d/%m/%Y %H:%M:%S")
    fim = p["DATA_HORA_FIM"] and datetime.strptime(p["DATA_HORA_FIM"], "%d/%m/%Y %H:%M:%S")
    # O samba que acaba à uma da manhã é do dia em que começou.
    ultimo = (fim - timedelta(hours=6)).date() if fim else inicio.date()
    ultimo = max(ultimo, inicio.date())
    if ultimo < hoje:
        return None
    coordenadas = ponto["coordinates"]
    while isinstance(coordenadas[0], list):  # às vezes vem um MultiPoint
        coordenadas = coordenadas[0]
    x, y = coordenadas[:2]
    bairro = (p["BAIRRO"] or "").strip()
    return {
        "titulo": titulo(p["NOME_EVENTO"], bairro),
        "descricao": DESCRICAO,
        "inicio": inicio.date().isoformat(),
        "fim": ultimo.isoformat(),
        "hora": f"{inicio:%H:%M}" if (inicio.hour, inicio.minute) != (0, 0) else None,
        "local": endereco(p, bairro),
        "bairro": bairro or None,
        "ponto": [round(x), round(y)],
        "formato": tipos[0],
        "tipo": tipos[1],
        "gratis": False,
        "url": MAPA.format(x=x, y=y, licenca=p["NUMERO_LICENCA"]),
    }


def titulo(nome: str, bairro: str) -> str:
    """ "RUA DE LAZER  HORTO" vira "Rua de Lazer Horto"; nome curto ganha o bairro."""
    nome = (texto_limpo(nome.replace("¿", "–")) or "").strip(" .-–|")
    nome = re.sub(r"\s+([,.!?])", r"\1", nome)
    letras = [c for c in nome if c.isalpha()]
    if sum(c.isupper() for c in letras) > len(letras) / 2:
        nome = capitalizar(nome)
    else:
        nome = nome[:1].upper() + _PALAVRA.sub(lambda m: _acento(m[0]), nome)[1:]
    if bairro and len(nome.split()) <= _CURTO and normalizar(bairro) not in normalizar(nome):
        nome = f"{nome} ({bairro})"
    return nome


_PALAVRA = re.compile(r"[^\W_]+(?:['’][^\W_]+)?")


def _acento(palavra: str) -> str:
    certa = _ACENTOS.get(palavra.lower())
    return palavra if not certa else certa if palavra[0].isupper() else certa.lower()


def capitalizar(texto: str) -> str:
    def uma(m: re.Match) -> str:
        p = m[0]
        if p.upper() in _SIGLAS:
            return "MCs" if p.upper() == "MCS" else p.upper()
        if m.start() and p.lower() in _MINUSCULAS:
            return p.lower()
        return _acento(p.capitalize())

    return _PALAVRA.sub(uma, texto)


def endereco(p: dict, bairro: str) -> str:
    """ "PRACA", "DA LIBERDADE", "640", "Savassi" → "Praça da Liberdade, 640 - Savassi"."""
    via = p["TIPO_LOGRADOURO"] or ""
    rua = capitalizar(f"{_VIAS.get(via, via)} {p['NOME_LOGRADOURO'] or ''}".strip())
    numero = (p["NUMERO_IMOVEL"] or "").strip()
    return " - ".join(filter(None, (", ".join(filter(None, (rua, numero))), bairro)))
