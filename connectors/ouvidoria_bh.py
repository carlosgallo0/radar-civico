"""Do que BH reclama: as reclamações que chegam à Ouvidoria da Prefeitura, contadas por tema.

O portal de dados abertos publica um arquivo por ano, que cresce todo mês, com uma linha por
manifestação. Daqui só sai contagem: por tema, por mês e por regional. As colunas que falam da
pessoa (gênero, tipo de manifestante) ou da saúde dela (remédio, especialidade, cirurgia) nem são
pedidas; o número do protocolo serve só para não contar duas vezes, e não é guardado.

A Prefeitura classifica cada reclamação num serviço, entre mais de mil. Os temas são nossos: as
regras estão em `TEMAS`, valem na ordem e olham só o nome do serviço.
"""

import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from typing import Any

from connectors.base import Item, RawItem
from connectors.indicadores_bh import PORTAL, PortalBH, PortalMudou

CONJUNTO = (
    "dados-gerais-das-manifestacoes-processadas-pela-ouvidoria-de-belo-horizonte"
    "-no-sistema-bh-digital"
)
PROTOCOLO, DATA = "No do ticket", "Data de registro da Manifestacao"
CAMPOS = (PROTOCOLO, DATA, "Regional", "Servico")
POR_VEZ = 20_000  # uns 4 MB por resposta
JANELA = 12  # meses no placar: um ano inteiro, para a época do ano não pesar
SERVICOS_POR_TEMA = 4
POUCOS = 10  # contagem menor que isso, numa regional, não é publicada

_MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
OUTROS = "outros"

# A primeira regra que serve decide; cada palavra vale como começo de palavra.
TEMAS = [
    (
        "animais",
        r"castrac|caes\b|gatos|anima[il]|veterinari|leishmaniose|aedes|roedor|vetores|peconhent",
    ),
    (
        "irregular",
        r"estabelecimento sem licenca|obra em andamento|edificac|condicoes sanitarias|invasao"
        r"|publicidade|camelos|mesas (e )?cadeiras|feiras|parcelamento do solo|parklet"
        r"|alimentos improprios|denuncia sobre medicamentos",
    ),
    (
        "servidor",
        r"servidor|gestao administrativa|comunicacao de irregularidade|concurso|processo seletivo"
        r"|greve|recursos humanos|escolaridade|licenca premio|remuneracao|previdenciario|uniformes"
        r"|pericia medica|conduta d|quinquenio|contagem de tempo|carreira|prova de vida",
    ),
    (
        "remedios",
        r"medicamento|farmacia|insumos|renovacao de receita|notificacao de receita",
    ),
    # Tudo junto: em abril de 2026 nasceu o serviço "Consulta Especializada", que antes caía em
    # "Consulta Médica de Saúde da Família". Separadas, uma parece dobrar e a outra, sumir.
    (
        "consultas",
        r"consulta medica|consulta odontologica|teleconsulta|medicos clinico|especializad"
        r"|especialidade|cirurgia|exame|internacao|tratamento fora|oftalmologia",
    ),
    (
        "urgencia",
        r"upa\b|pronto atendimento|samu\b|atendimento movel|hospital|saude mental|cersam|urgencia",
    ),
    (
        "posto",
        r"saude da familia|unidades? de saude|centros? de saude|usuarios (da|de) saude|vacina"
        r"|odontologic|atencao domiciliar|saude da mulher|procedimentos medicos"
        r"|prontuario|telefonico saude|equipes complementares",
    ),
    (
        "lixo",
        r"lixo|lixeirinha|coleta|entulho|varricao|capina|limpeza|deposicao|lote vago|ponto limpo"
        r"|recebimento de pequenos volumes|lavacao de vias|esgoto",
    ),
    ("barulho", r"sonora|fogos de artificio"),
    ("arvores", r"arvore"),
    (
        "onibus",
        r"onibus|transporte coletivo|cartao bhbus",
    ),
    (
        "transito",
        r"transito|sinalizacao|veiculos?|semaforo|circulacao|dispositivos de seguranca|pedestre"
        r"|estacionamento|infrator|radar|bhtrans|ciclovia|taxi\b|patinete|multas?",
    ),
    (
        "ruas",
        r"via publica|vias publicas|tapa buraco|recapeamento|passeio|calcada|pracas?\b|parques?\b"
        r"|drenagem|boca de lobo|sarjeta|iluminacao|obras publicas|passarela|escada|fiacao"
        r"|quadras|contencao",
    ),
    (
        "escolas",
        r"escola|creche|educacao infantil|educaciona|educando|ensino",
    ),
    (
        "impostos",
        r"iptu|itbi|iss\b|issqn|receita municipal|divida|tributos|taxas|fazenda|debitos"
        r"|nota fiscal|bh nota 10",
    ),
    (
        "social",
        r"assistencia social|situacao de rua|cras\b|creas\b|cadastro unico|cadunico|bolsa|habitacao"
        r"|restaurante popular|minha casa|situacao de pobreza",
    ),
]
_REGRAS = [(tema, re.compile(rf"\b(?:{regra})")) for tema, regra in TEMAS]


def simples(texto: str | None) -> str:
    """Minúsculas, sem acento nem pontuação: o mesmo serviço aparece escrito de vários jeitos."""
    sem_acento = unicodedata.normalize("NFD", texto or "").encode("ascii", "ignore").decode()
    return " ".join(re.findall(r"[a-z0-9]+", sem_acento.lower()))


def tema_de(servico: str | None) -> str:
    nome = simples(servico)
    return next((tema for tema, regra in _REGRAS if regra.search(nome)), OUTROS)


def _legivel(servico: str) -> str:
    """O travessão vem como "?" no arquivo, e alguns nomes, em maiúsculas."""
    nome = " ".join(re.sub(r"\s+[?–-]\s+", ": ", servico).split())
    return nome.capitalize() if nome.isupper() else nome


class ConectorOuvidoriaBH(PortalBH):
    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: a Prefeitura troca os arquivos dos meses anteriores.
        return [
            RawItem(
                source_id=self.name,
                url=f"{PORTAL}/{CONJUNTO}",
                payload=contar([linha for id_ in self._dois_anos() for linha in self._ler(id_)]),
            )
        ]

    def _dois_anos(self) -> list[str]:
        """O arquivo mais completo do ano corrente e o do anterior."""
        por_ano: dict[int, tuple[int, str]] = {}
        # "2026.jan-nov.dados.abertos.csv" vai até novembro.
        nome = rf"(\d{{4}})\.(?:[a-z]{{3}}-)?({'|'.join(_MESES)})\."
        for r in self._pedir("package_show", id=CONJUNTO)["resources"]:
            achado = re.match(nome, r["name"].lower())
            if achado and r["datastore_active"]:
                ano, mes = int(achado[1]), _MESES.index(achado[2]) + 1
                por_ano[ano] = max(por_ano.get(ano, (0, "")), (mes, r["id"]))
        if not por_ano:
            raise PortalMudou("Nenhum arquivo da Ouvidoria")
        ultimo = max(por_ano)
        if por_ano.get(ultimo - 1, (0, ""))[0] != 12:
            raise PortalMudou(f"O arquivo da Ouvidoria de {ultimo - 1} não vai até dezembro")
        return [por_ano[ultimo - 1][1], por_ano[ultimo][1]]

    def _ler(self, id_: str) -> list[dict[str, Any]]:
        linhas: list[dict[str, Any]] = []
        while True:
            lido = self._pedir(
                "datastore_search",
                resource_id=id_,
                filters='{"Tipologia": "Reclamação"}',
                fields=",".join(CAMPOS),
                sort="_id",
                limit=POR_VEZ,
                offset=len(linhas),
            )
            linhas += lido["records"]
            if len(linhas) >= lido["total"]:
                return linhas
            if not lido["records"]:
                raise PortalMudou(f"Vieram {len(linhas)} linhas de {lido['total']}")

    def parse(self, raw: RawItem) -> list[Item]:
        return [
            Item(
                source_id=raw.source_id,
                tipo="indicador",
                titulo="Reclamações à Ouvidoria da Prefeitura de BH",
                url=raw.url,
            )
        ]


def contar(linhas: list[dict[str, Any]]) -> dict[str, Any]:
    """Uma reclamação por protocolo. O placar é dos últimos 12 meses; os meses, de tudo que veio."""
    unicas = {linha[PROTOCOLO]: linha for linha in linhas}.values()
    por_mes: dict[str, Counter[str]] = defaultdict(Counter)
    com_mes = []
    for linha in unicas:
        if data := re.match(r"\d\d/(\d\d)/(\d{4})", linha[DATA] or ""):
            mes = f"{data[2]}-{data[1]}"
            tema = tema_de(linha["Servico"])
            por_mes[mes][tema] += 1
            com_mes.append((mes, tema, linha))
    if len(com_mes) < 0.99 * len(unicas) or len(por_mes) <= JANELA:
        raise PortalMudou("As datas da Ouvidoria mudaram de formato, ou faltam meses")

    meses = sorted(por_mes)
    janela = set(meses[-JANELA:])
    temas: Counter[str] = Counter()
    regionais: dict[str, Counter[str]] = defaultdict(Counter)
    servicos: dict[str, Counter[str]] = defaultdict(Counter)
    nomes: dict[str, Counter[str]] = defaultdict(Counter)
    for mes, tema, linha in com_mes:
        if mes not in janela:
            continue
        temas[tema] += 1
        regionais[_regional(linha["Regional"])][tema] += 1
        chave = simples(linha["Servico"])
        servicos[tema][chave] += 1
        nomes[chave][_legivel(linha["Servico"] or "")] += 1
    total = temas.total()
    sem_regional = regionais.pop("", Counter()).total()
    if temas[OUTROS] > total / 5 or sem_regional > total / 2:
        raise PortalMudou("Os nomes dos serviços ou das regionais da Ouvidoria mudaram")
    return {
        "indicador": "reclamacoes",
        "de": min(janela),
        "ate": max(janela),
        "total": total,
        "sem_regional": sem_regional,
        "meses": meses,
        "temas": {
            tema: {
                "total": n,
                "meses": [por_mes[mes][tema] for mes in meses],
                "servicos": [
                    {"nome": nomes[chave].most_common(1)[0][0], "total": quantas}
                    for chave, quantas in servicos[tema].most_common(SERVICOS_POR_TEMA)
                    if chave and quantas >= POUCOS
                ],
            }
            for tema, n in temas.most_common()
        },
        "regionais": {
            nome: {
                "total": contagem.total(),
                "temas": {t: n if n >= POUCOS else None for t, n in contagem.most_common()},
            }
            for nome, contagem in sorted(regionais.items())
        },
    }


def _regional(texto: str | None) -> str:
    """ "CENTRO-SUL" → "Centro-Sul"; vazio quando a reclamação não diz onde.

    O Hipercentro fica dentro da Centro-Sul, e só virou opção à parte em 2025.
    """
    nome = (texto or "").strip().title()
    return "Centro-Sul" if nome == "Hipercentro" else nome
