"""Câmara Municipal de BH: as comissões, quem está em cada uma e o que elas discutem.

Tudo sai de páginas abertas do portal:
- a lista das comissões em atividade, permanentes e temporárias (CPIs, de estudo…);
- a página de cada uma: os assuntos, o dia fixo de reunião, os membros com os cargos e as
  reuniões, as próximas e as últimas, com a finalidade das audiências públicas;
- de cada reunião recente, o resultado (ou, antes dela, a pauta) em .docx: cada projeto e
  requerimento, com ementa ou finalidade, autoria, relator e o que aconteceu.

As pautas são o caminho para saber o que cada vereador propõe: a busca de proposições recusa
robôs (ADR 0007 e 0015), mas quase todo projeto passa pela Comissão de Legislação e Justiça.

O robots.txt pede 10 s entre acessos. Uma rodada lê a lista, 9 permanentes, até 4 temporárias
e até 5 reuniões (2 acessos cada): uns 4 minutos, dentro dos 6 de cada fonte.
"""

import re
from collections.abc import Iterator
from datetime import date, datetime, timedelta
from urllib.parse import unquote

from selectolax.lexbor import LexborHTMLParser as HTMLParser
from selectolax.lexbor import LexborNode as Node

from connectors.base import Item, RawItem
from connectors.cmbh_plenario import (
    _RESULTADO,
    autores,
    hoje_em_bh,
    paragrafos_do_docx,
)
from connectors.http import ClienteEducado
from connectors.leis import BRASILIA, RespostaInesperada

PORTAL = "https://www.cmbh.mg.gov.br"
LISTA = f"{PORTAL}/atividade-legislativa/comissoes"
REUNIOES = f"{PORTAL}/sites/all/modules/consulta_reunioes_v2"
DETALHE = "https://cmbhsilint.cmbh.mg.gov.br/silinternet/servico/reuniao?id="
PAGINA_DA_REUNIAO = f"{PORTAL}/atividade-legislativa/pesquisar-reunioes/"

# Tipos de comissão temporária cuja página vale abrir: as que investigam ou estudam um tema.
# As de emenda à Lei Orgânica e de veto duram um projeto só e entram só pelo nome.
COM_PAGINA = {"cpi", "estudo", "processante", "representacao"}
MAXIMO_DE_TEMPORARIAS = 4
MAXIMO_DE_REUNIOES = 5
DIAS_A_FRENTE = 2  # a pauta sai um ou dois dias antes da reunião
# Visita técnica não tem pauta nem resultado.
_SEM_PAUTA = re.compile(r"^Visita", re.IGNORECASE)

_FORMULARIO = {
    "metodo": "", "paginaRequerida": "1", "urlReuniao": "", "mobile": "0", "idReuniao": "",
    "buscaViaUrl": "", "data": "", "orgaoPromotor": "", "assunto": "[assunto]",
}  # fmt: skip

# Espécie no documento → sigla do Radar. As que não estão aqui guardam o nome por extenso.
SIGLAS = {
    "PROJETO DE LEI": "PL",
    "PROJETO DE LEI COMPLEMENTAR": "PLC",
    "PROPOSTA DE EMENDA À LEI ORGÂNICA": "PELO",
    "PROJETO DE RESOLUÇÃO": "PRE",
    "PROJETO DE DECRETO LEGISLATIVO": "PDL",
}
_CABECALHO = re.compile(
    r"^(?P<especie>[A-ZÁÉÍÓÚÂÊÔÃÕÇ ]+?) (?P<numero>\d+)/(?P<ano>\d{4})"
    r"(?: - (?P<turno>[A-ZÁÉÍÓÚÂÊÔÃÕÇ ]+))?\s*$"
)
_CAMPOS = {
    "EMENTA": "ementa",
    "FINALIDADE": "finalidade",
    "SOLICITAÇÃO": "solicitacao",
    "DESTINATÁRIO": "destinatario",
    "AUTORIA": "autoria",
    "RELATOR(A)": "relator",
    "CONCLUSÃO DO PARECER": "parecer",
    "PROPOSTA DE DILIGÊNCIA": "diligencia",
    "DATA": "data",
}
_CAMPO = re.compile(r"^(?P<rotulo>[A-ZÁÉÍÓÚÂÊÔÃÕÇ() ]+):\s*(?P<valor>.*)$")
_TURNOS = {"PRIMEIRO TURNO": "1º turno", "SEGUNDO TURNO": "2º turno"}


class ConectorCmbhComissoes:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        hoje = hoje_em_bh()
        lista = ler_lista(self._pagina(LISTA))
        raws = [RawItem(source_id=self.name, url=LISTA, payload={"registro": "lista", **lista})]
        abrir = (
            lista["permanentes"]
            + [c for c in lista["temporarias"] if c["tipo"] in COM_PAGINA][:MAXIMO_DE_TEMPORARIAS]
        )
        comissoes = []
        for resumo in abrir:
            comissao = {**resumo, **ler_comissao(self._pagina(resumo["url"]))}
            comissoes.append(comissao)
            raws.append(
                RawItem(
                    source_id=self.name,
                    url=resumo["url"],
                    payload={"registro": "comissao", **comissao},
                )
            )
        desde = since.astimezone(BRASILIA).date()
        for comissao, reuniao in escolher_reunioes(comissoes, desde, hoje):
            if raw := self._reuniao(comissao, reuniao):
                raws.append(raw)
        return raws

    def parse(self, raw: RawItem) -> list[Item]:
        dados = raw.payload
        if dados["registro"] == "lista":
            titulo = "Comissões da Câmara de BH"
        elif dados["registro"] == "comissao":
            titulo = f"Comissão: {dados['nome']}"
        else:
            titulo = f"{dados['comissao']}: {dados['titulo']}"
        return [Item(source_id=raw.source_id, tipo="ato_oficial", titulo=titulo, url=raw.url)]

    def _pagina(self, url: str) -> str:
        return self._cliente.obter(url).decode("utf-8", "replace")

    def _reuniao(self, comissao: dict, reuniao: dict) -> RawItem | None:
        campos = {**_FORMULARIO, "urlReuniao": DETALHE + reuniao["id"]}
        detalhe = self._cliente.consultar(f"{REUNIOES}/proxy.php", campos).decode(
            "utf-8", "replace"
        )
        documento, endereco = documento_da_reuniao(detalhe)
        if not endereco:  # a pauta ainda não saiu
            return None
        paragrafos = paragrafos_do_docx(self._cliente.obter(endereco))
        return RawItem(
            source_id=self.name,
            url=PAGINA_DA_REUNIAO + reuniao["id"],
            payload={
                "registro": "reuniao",
                "comissao": comissao["nome"],
                "comissao_url": comissao["url"],
                "dia": reuniao["dia"],
                "titulo": reuniao["titulo"],
                "finalidade": reuniao["finalidade"],
                "documento": documento,
                **ler_pauta(paragrafos),
            },
        )


def ler_lista(html: str) -> dict:
    """As comissões em atividade: as permanentes e, das temporárias, o tipo e o nome."""
    pagina = HTMLParser(html)
    permanentes = [
        {"nome": a.text(strip=True), "tipo": "permanente", "url": _endereco(a)}
        for a in pagina.css("ul.com_permanentes li a[href]")
    ]
    if not permanentes:
        raise RespostaInesperada("A lista de comissões da Câmara de BH mudou")
    temporarias = []
    for caixa in pagina.css("div.comissoes_t"):
        grupo = caixa.css_first("p")
        for a in caixa.css("li a[href]"):
            tipo = re.search(r"/temporarias/([a-z]+)/", a.attributes["href"])
            if tipo:  # "Suspensas" e "Encerradas" levam a outras listas
                temporarias.append(
                    {
                        "nome": _limpo(a.text()),
                        "tipo": _TIPOS.get(tipo[1], tipo[1]),
                        "grupo": _limpo(grupo.text()) if grupo else None,
                        "url": _endereco(a),
                    }
                )
    return {"permanentes": permanentes, "temporarias": temporarias}


# No endereço, "cp" é a processante; o resto já tem nome bom.
_TIPOS = {"cp": "processante"}


def ler_comissao(html: str) -> dict:
    """Assuntos, reunião fixa, prazo, membros e reuniões de uma comissão."""
    pagina = HTMLParser(html)
    composicao = _depois_do_titulo(pagina, "Composição da Comissão")
    if composicao is None:
        raise RespostaInesperada("Página de comissão sem a composição")
    return {
        "assuntos": [
            _limpo(li.text()).rstrip(";.")
            for li in pagina.css(".node-comissoes .field-name-body li")
        ],
        "reuniao_fixa": _reuniao_fixa(pagina),
        "prazo": _prazo(pagina),
        "membros": ler_membros(composicao),
        "proximas": ler_reunioes(pagina.css_first(".bloco-posterior")),
        "anteriores": ler_reunioes(pagina.css_first(".bloco-anterior")),
    }


def ler_membros(caixa: Node) -> list[dict]:
    """Efetivos e suplentes, na ordem da página, com o cargo (presidente, vice, relator)."""
    membros = []
    for celula in caixa.css("div[class^='views-field']"):
        link = celula.css_first("h5 a")
        if not link:
            continue  # o cabeçalho "EFETIVOS" / "SUPLENTES"
        suplente = "suplente" in celula.attributes.get("class", "")
        cargo = celula.css_first("i")
        cargo = _limpo(cargo.text()) if cargo else ""
        membros.append(
            {
                "nome": _limpo(link.text()),
                "cargo": cargo if cargo and not suplente else None,
                "suplente": suplente,
            }
        )
    return membros


def ler_reunioes(caixa: Node | None) -> list[dict]:
    if caixa is None:
        return []
    reunioes = []
    for li in caixa.css("ul.lista-bloco > li"):
        link = li.css_first("h5 a[href]")
        if not link:
            continue
        titulo = _limpo(link.text())
        data = re.search(r"(\d{2}/\d{2}/\d{4})", titulo)
        if not data:
            continue
        finalidade = next(
            (
                _limpo(p.text())
                for p in li.css("p")
                if "cancelada" not in p.attributes.get("class", "")
            ),
            None,
        )
        reunioes.append(
            {
                "id": link.attributes["href"].rstrip("/").rsplit("/", 1)[-1],
                "titulo": re.sub(r"\s*-\s*\d{2}/\d{2}/\d{4}.*$", "", titulo),
                "dia": datetime.strptime(data[1], "%d/%m/%Y").date().isoformat(),
                "finalidade": re.sub(r"^.*?Finalidade:\s*", "", finalidade) if finalidade else None,
                "cancelada": li.css_first("p.cancelada") is not None,
            }
        )
    return reunioes


def escolher_reunioes(
    comissoes: list[dict], desde: date, hoje: date
) -> Iterator[tuple[dict, dict]]:
    """As reuniões que valem uma visita: as que passaram desde a última coleta (resultado), da
    mais nova para a mais velha, e depois as dos próximos dias (pauta). No máximo 5."""
    passadas, proximas = [], []
    ate = hoje + timedelta(days=DIAS_A_FRENTE)
    for comissao in comissoes:
        for reuniao in comissao["anteriores"] + comissao["proximas"]:
            dia = date.fromisoformat(reuniao["dia"])
            if reuniao["cancelada"] or _SEM_PAUTA.match(reuniao["titulo"]):
                continue
            if desde <= dia <= hoje:
                passadas.append((comissao, reuniao))
            elif hoje < dia <= ate:
                proximas.append((comissao, reuniao))
    passadas.sort(key=lambda par: par[1]["dia"], reverse=True)
    proximas.sort(key=lambda par: par[1]["dia"])
    vistas = set()
    for comissao, reuniao in passadas + proximas:
        if reuniao["id"] in vistas:
            continue
        vistas.add(reuniao["id"])
        if len(vistas) > MAXIMO_DE_REUNIOES:
            return
        yield comissao, reuniao


def documento_da_reuniao(html: str) -> tuple[str | None, str | None]:
    """O resultado, se já saiu; senão, a pauta. Só os .docx: as atas vêm em PDF."""
    achados = {}
    for item in HTMLParser(html).css("li"):
        titulo = item.css_first("h4")
        link = item.css_first("a[href]")
        if not titulo or not link or ".docx" not in item.text():
            continue
        nome = titulo.text(strip=True)
        if nome.startswith("Resultado da reuni"):
            achados["resultado"] = link.attributes["href"]
        elif nome.startswith("Pauta d"):
            achados["pauta"] = link.attributes["href"]
    for documento in ("resultado", "pauta"):
        if documento in achados:
            return documento, achados[documento]
    return None, None


def ler_pauta(paragrafos: list[str]) -> dict:
    """O que a reunião discutiu: se aconteceu, a audiência pública e cada proposição."""
    situacao = next(
        (p for p in paragrafos[:3] if re.match(r"^Reunião (não )?realizada", p, re.IGNORECASE)),
        None,
    )
    audiencia = next(
        (
            p.split(":", 1)[1].strip()
            for p in paragrafos
            if p.startswith("Audiência Pública:") and "Não Prevista" not in p
        ),
        None,
    )
    itens: list[dict] = []
    atual: dict | None = None
    for texto in paragrafos:
        if texto.startswith("Encerramento da reunião"):
            break
        if cabecalho := _CABECALHO.match(texto):
            especie = cabecalho["especie"].strip()
            atual = {
                "sigla": SIGLAS.get(especie),
                "especie": especie.capitalize(),
                "numero": cabecalho["numero"],
                "ano": cabecalho["ano"],
                "turno": _TURNOS.get((cabecalho["turno"] or "").strip(), None),
                "autores": [],
                "relator": None,
                "resultado": None,
            }
            itens.append(atual)
        elif atual is None:
            continue
        elif (campo := _CAMPO.match(texto)) and campo["rotulo"].strip() in _CAMPOS:
            chave = _CAMPOS[campo["rotulo"].strip()]
            valor = campo["valor"].strip()
            if chave == "autoria":
                atual["autores"] = autores(valor)
            elif chave == "relator":
                atual["relator"] = re.sub(r"^\s*Ver\.\s*\(a\)\s*", "", valor).strip(" .") or None
            elif valor:
                atual[chave] = valor
        elif _RESULTADO.match(texto):
            atual["resultado"] = texto.rstrip(".")
    return {"situacao": situacao, "audiencia": audiencia, "itens": itens}


def _depois_do_titulo(pagina: HTMLParser, titulo: str) -> Node | None:
    """A caixa que vem logo depois de um h2 com esse título."""
    for h2 in pagina.css("h2"):
        if _limpo(h2.text()) == titulo:
            irmao = h2.next
            while irmao is not None and irmao.tag != "div":
                irmao = irmao.next
            return irmao
    return None


def _reuniao_fixa(pagina: HTMLParser) -> dict | None:
    caixa = pagina.css_first("#block-consulta-comissoes-dadosr-comissoes-permanentes")
    if not caixa:
        return None
    campos = {}
    for p in caixa.css("p"):
        rotulo = p.css_first("strong")
        if rotulo:
            campos[_limpo(rotulo.text()).rstrip(":")] = _limpo(p.text()).split(":", 1)[-1].strip()
    if not campos.get("Dia de Reunião"):
        return None
    return {
        "dia": campos["Dia de Reunião"],
        "hora": campos.get("Horário"),
        "local": campos.get("Local"),
    }


def _prazo(pagina: HTMLParser) -> str | None:
    for p in pagina.css("p"):
        if p.text().strip().startswith("Prazo da comissão"):
            data = re.search(r"(\d{2}/\d{2}/\d{4})", p.text())
            return datetime.strptime(data[1], "%d/%m/%Y").date().isoformat() if data else None
    return None


def _endereco(a: Node) -> str:
    href = unquote(a.attributes["href"])
    return href if href.startswith("http") else PORTAL + href


def _limpo(texto: str) -> str:
    return " ".join(texto.replace("\xa0", " ").split())
