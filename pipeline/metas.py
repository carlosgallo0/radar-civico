"""O que a Prefeitura prometeu para o ano e o que entregou, meta por meta.

Junta duas fontes abertas da Prefeitura e grava `site/src/lib/metas.json`:

- a execução das metas físicas do plano plurianual (portal de dados abertos), com o previsto, o
  feito e a justificativa oficial. Só entra o balanço do ano fechado (3º quadrimestre): no meio
  do ano, uma meta em zero pode ter prazo em dezembro;
- as obras em execução e as paradas (BHMap, `EMPREENDIMENTOS_SUDECAP`), com o lugar no mapa.

A mesma meta aparece em várias linhas (uma por regional, por exemplo): aqui elas são somadas. Em
2025, a reforma administrativa ainda partiu metas em duas: o previsto ficou no órgão extinto e o
feito, no novo. Sem juntar as duas, uma meta cumprida pareceria abandonada.

Não é recorrente: roda à mão, em fevereiro, quando sai o balanço do ano anterior.

Uso: uv run python -m pipeline.metas
"""

import json
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from connectors.http import ClienteEducado
from connectors.leis import BRASILIA
from pipeline.bacias import Projecao, linhas
from pipeline.territorios import (
    CKAN,
    OBRAS,
    TAMANHO_MAXIMO,
    DadosMudaram,
    camada,
)

SAIDA = Path(__file__).resolve().parents[1] / "site/src/lib/metas.json"
CONJUNTO = "ppag-monitoramento"
PAGINA = f"https://ckan.pbh.gov.br/dataset/{CONJUNTO}"

# A Prefeitura muda o nome das colunas quase todo ano.
COLUNAS = {
    "orgao": ("Descricao UO", "Nome UO", "Nome", "Nome_UO"),
    "funcao": ("Descricao Funcao",),
    "acao": ("Descricao Acao", "Nome Acao", "Nome_acao"),
    "meta": ("Descricao Subacao", "Nome Subacao", "Nome_subacao"),
    "produto": ("Descricao Produto", "Produto"),
    "unidade": ("Descricao Unidade de Medida", "Unidade Medida", "Unidade_Medida"),
    "previsto": ("Meta prevista", "Quant.Orcada", "Quant_Orcada"),
    "feito": ("Meta executada", "Quant.Executada", "Quant_Executada"),
    "explicacao": ("Observacao a respeito da meta", "Justificativa"),
}
OPCIONAIS = {"funcao"}  # só existe a partir de 2024
AREAS = {
    "educacao": "Educação",
    "assistencia social": "Assistência e direitos",
    "direitos da cidadania": "Assistência e direitos",
    "saude": "Saúde",
    "habitacao": "Moradia e vilas",
    "saneamento": "Lixo, limpeza e drenagem",
    "urbanismo": "Ruas, praças e trânsito",
    "transporte": "Ruas, praças e trânsito",
    "gestao ambiental": "Parques e meio ambiente",
    "agricultura": "Parques e meio ambiente",
    "cultura": "Cultura",
    "desporto e lazer": "Esporte e lazer",
    "seguranca publica": "Segurança",
    "trabalho": "Trabalho, turismo e comércio",
    "comercio e servicos": "Trabalho, turismo e comércio",
    "administracao": "Gestão da Prefeitura",
    "ciencia e tecnologia": "Gestão da Prefeitura",
}
# Uma sobra pequena não é promessa quebrada: 95% do previsto já conta como cumprida.
CUMPRIU = 0.95

REFORMA = re.compile(r"\bu[oe] nova\b|na u[oe] extinta")
OUTRO_CODIGO = re.compile(
    r"realizado no sequencial|realizadas nos sequenciais|foi criada a subacao"
    r"|acoes foram realizadas pel"
)
INFORMADA_POR_OUTRO = re.compile(
    r"^meta fisica informada pela \w+$|^executado pela \w+ sequencial \d+$"
)
# Vale o motivo que aparece primeiro no texto. O texto oficial fica sempre inteiro ao lado.
MOTIVOS = {
    "dinheiro": r"(?:restricao|dotacao|corte|insuficiencia) (?:na dotacao )?orcament"
    r"|restricao \d? ?orcamentaria|dotacao|corte|financiamento|recursos do credito"
    r"|(?:ausencia|liberacao|destinacao) de recursos",
    "decisao": r"prioridade|descontinuad|inativacao|reprogramada as acoes|emenda autorizativa"
    r"|mudancas? de gestao|realinhamento|metodologia|impedimentos? tecnico|revogar"
    r"|nova estrategia|remanejamento",
    "atraso": r"licita|contrato|contratual|\bobras?\b|atras|andamento|em execucao|projeto basico"
    r"|orgaos externos|aguarda|remocoes|imprevistos|levantamentos topograficos|reassentamento",
    "procura": r"demanda|procura|adesao|interessad|inscri|menor quantidade"
    r"|menor do que o (?:previsto|esperado)|protocolo|nao houve necessidade|apenas uma oferta",
}
SO_RESTRICAO = re.compile(
    r"^(?:restricao (?:\d )?(?:administrativas?|institucional)(?: e? ?ou gerenciais)? ?)+$"
)
SIGLAS = set(
    "BH PBH LGBT EJA PAA PAEFI CREAS CRAS PAIF ILPI NAMSEP URPV CTRS CTR BR BHLAB HOB PPP PMAT "
    "SBN ODS TIC RMI PEA PEI PEF PAEI PMPV ERE COVID AAT COMURB CRTT ADES FMC CORAS CLAS CIAM "
    "SMEL PMMG CRLGBT UPA CERSAM CREAB CREPPD BRT AVCB SLU COPASA MAP II III PEC BID TMI SMASAC "
    "GMBH CRJ CRPI PNAB FPMZB UMEI PCCI CEMAR V LA-PSC".split()
)
# Nome próprio que o plano escreve todo em maiúsculas (ou, depois da nossa conta, em minúsculas).
NOMES = (
    "Belo Horizonte|Pampulha|Amazonas|Lagoinha|Izidora|Isidoro|Taquaril|Macaúbas|Belotur|"
    "Libras|Cristiano Machado|Cabana do Pai Tomaz|Banco Mundial|Vila Viva|Morro das Pedras|"
    "Várzea da Palma|São Tomaz|Aglomerado Aeroporto|Pedreira Prado Lopes|Flor de Liz|"
    "Flavita Bretas|Vilarinho|Nado|Jatobá|Olaria|Cachoeirinha|Túnel/Camarões|Onça|"
    "Bairro das Indústrias|Unesco|Drenurbs|Mata Atlântica|Bolsa Moradia|Moradia Primeiro|"
    "Morada Segura|Cadastro Único|CadÚnico|Benvinda|Centro POP|SUAS-BH|do SUAS|OBSMOB-BH|"
    "Escola Aberta|Escola Integrada|Escola nas Férias|Várzea Viva|Vida Ativa|"
    "Esporte Esperança|Superar|Prometi|João de Barro|Arena da Cultura|Estamos Juntos|"
    "Guarda Municipal|Parque Municipal|Pacto Global|Cresan|Abastecer|Clic|CEVAE|"
    "Vida no Trânsito|Falando com o Mundo|Papo Aberto|Datacenter|Cultura Viva|Vetor Oeste|"
    "Operação Oxigênio|Lote Limpo|Antônio Carlos|Pedro I|CERSAM"
).split("|")
_NOMES = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, NOMES)) + r")(?!\w)", re.I)
_COMO = {n.lower(): n for n in NOMES}


def numero(texto: Any) -> float:
    """ "3.157" é três mil, "123,65" é cento e vinte e três; vazio é zero."""
    texto = str(texto or "").strip()
    if "," in texto or re.fullmatch(r"\d{1,3}(\.\d{3})+", texto):
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return float(texto or 0)
    except ValueError:
        raise DadosMudaram(f"meta que não é número: {texto!r}") from None


def simples(texto: Any) -> str:
    sem = unicodedata.normalize("NFD", str(texto or "").lower())
    sem = "".join(c for c in sem if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", sem).split())


def frase(texto: str) -> str:
    """Nome todo em maiúsculas vira frase, sem estragar sigla nem nome próprio."""
    texto = " ".join(str(texto or "").split()).strip(" .")
    letras = [c for c in texto if c.isalpha()]
    if sum(c.isupper() for c in letras) > 0.6 * len(letras):
        texto = re.sub(
            r"[^\W\d_]+(?:-[^\W\d_]+)*",
            lambda m: m.group() if m.group() in SIGLAS else m.group().lower(),
            texto,
        )
        texto = _NOMES.sub(lambda m: _COMO[m.group().lower()], texto)
    return texto[:1].upper() + texto[1:]


def nome_da_meta(texto: str) -> str:
    emenda = re.match(r"^E\.(?: I\.)? - LOA (\d+)/(\d{4})", texto)
    if emenda:
        return f"Emenda da Câmara nº {emenda[1]}/{emenda[2]}"
    return frase(texto)


def padronizar(registros: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """As linhas da Prefeitura, com os nossos nomes de coluna. Sem a Câmara, que é outro poder."""
    if not registros:
        raise DadosMudaram("o balanço das metas veio vazio")
    campos: dict[str, str] = {}
    for nosso, deles in COLUNAS.items():
        achado = next((c for c in deles if c in registros[0]), None)
        if achado:
            campos[nosso] = achado
        elif nosso not in OPCIONAIS:
            raise DadosMudaram(f"a coluna de {nosso} mudou de nome")
    saida = []
    for r in registros:
        linha: dict[str, Any] = {n: str(r[c] or "").strip() for n, c in campos.items()}
        linha["previsto"] = numero(linha["previsto"])
        linha["feito"] = numero(linha["feito"])
        if "camara municipal" not in simples(linha["orgao"]):
            saida.append(linha)
    return saida


def motivo(explicacoes: list[str]) -> str:
    texto = simples(" ".join(explicacoes))
    if not texto:
        return "nada"
    if SO_RESTRICAO.match(texto):
        return "vaga"
    onde = {n: m.start() for n, regra in MOTIVOS.items() if (m := re.search(regra, texto))}
    return min(onde, key=lambda n: onde[n]) if onde else "outro"


def _so_da_reforma(explicacao: str) -> str:
    """Tira o aviso da reforma, que não explica a meta; o que sobrar é a explicação."""
    if not REFORMA.search(simples(explicacao)):
        return explicacao
    resto = re.sub(
        r"Meta f[ií]sica executada na U[OE] nova.*?(?:Administrativa|$)\.?", "", explicacao
    )
    resto = re.sub(
        r"Meta\s+prevista\s+(?:anual\s+)?zerada.*?(?:Reforma\s+Administrativa|$)\.?", "", resto
    )
    resto = re.sub(r"Nesta\s+UO\s+deve.*$", "", resto)
    return resto.strip(" .") + "." if resto.strip(" .") else ""


def area(linha: dict[str, Any]) -> str:
    funcao = simples(linha.get("funcao"))
    # Restaurante popular e agricultor familiar estão em "Comércio" no orçamento.
    if funcao in {"comercio e servicos", "agricultura"} and "alimentar" in simples(linha["orgao"]):
        return "Assistência e direitos"
    if funcao not in AREAS:
        raise DadosMudaram(f"área nova no plano: {funcao!r}")
    return AREAS[funcao]


def juntar(linhas_: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], Counter]:
    """Uma entrada por meta, com o previsto e o feito somados, e a conta do que ficou de fora."""
    grupos: dict[tuple[str, ...], list[dict[str, Any]]] = defaultdict(list)
    for r in linhas_:
        grupos[tuple(simples(r[c]) for c in ("meta", "acao", "produto", "unidade"))].append(r)
    metas, fora = [], Counter()
    for grupo in grupos.values():
        # Um órgão repete a meta do outro só para dizer que quem informa é o outro.
        proprias = [
            r
            for r in grupo
            if r["feito"] or not INFORMADA_POR_OUTRO.match(simples(r["explicacao"]))
        ]
        if not proprias:
            fora["mudou"] += 1
            continue
        com_previsao = [r for r in proprias if r["previsto"] > 0]
        previsto = sum(r["previsto"] for r in com_previsao)
        feito = sum(r["feito"] for r in proprias)
        if not previsto:
            fora["sem_previsao"] += 1
            continue
        if not feito and all(
            REFORMA.search(simples(r["explicacao"]))
            or OUTRO_CODIGO.search(simples(r["explicacao"]))
            for r in com_previsao
        ):
            fora["mudou"] += 1
            continue
        por_cento = simples(proprias[0]["unidade"]).startswith("percentual")
        if por_cento:  # porcentagem não se soma
            previsto, feito = previsto / len(com_previsao), feito / len(com_previsao)
        # As regionais repetem o texto, às vezes só com outra pontuação: fica um de cada.
        textos = (" ".join(_so_da_reforma(r["explicacao"]).split()) for r in proprias)
        explicacoes = list({simples(t): t for t in textos if len(t) > 3}.values())
        parte = feito / previsto
        metas.append(
            {
                "linha": com_previsao[0],
                "previsto": round(previsto, 2),
                "feito": round(feito, 2),
                "por_cento": por_cento,
                "situacao": "zero" if not feito else "cumprida" if parte >= CUMPRIU else "parte",
                "explicacoes": explicacoes,
            }
        )
    return metas, fora


def placar(metas: list[dict[str, Any]]) -> dict[str, int]:
    conta = Counter(m["situacao"] for m in metas)
    return {s: conta[s] for s in ("cumprida", "parte", "zero")}


def para_o_site(m: dict[str, Any]) -> dict[str, Any]:
    linha = m["linha"]
    saida = {
        "nome": nome_da_meta(linha["meta"]),
        "produto": linha["produto"].lower(),
        "area": area(linha),
        "orgao": frase(linha["orgao"]),
        "previsto": m["previsto"],
        "feito": m["feito"],
        "situacao": m["situacao"],
    }
    if m["por_cento"]:
        saida["por_cento"] = True
    if m["explicacoes"]:
        saida["explicacoes"] = m["explicacoes"]
    if m["situacao"] != "cumprida":
        saida["motivo"] = motivo(m["explicacoes"])
    return saida


def balancos(recursos: list[dict[str, Any]]) -> dict[int, dict[str, Any]]:
    """De cada ano fechado, a versão mais nova do balanço."""
    achados: dict[int, dict[str, Any]] = {}
    for r in recursos:
        nome = re.match(r"(\d{4}) - 3º Q\b", r["name"].strip())
        if not nome or not r.get("datastore_active"):
            continue
        ano = int(nome[1])
        if ano not in achados or r["last_modified"] > achados[ano]["last_modified"]:
            achados[ano] = r
    if not achados:
        raise DadosMudaram("nenhum balanço de ano fechado no portal")
    return dict(sorted(achados.items()))


# O cadastro de obras escreve quase tudo sem acento.
ACENTOS = {
    simples(p): p
    for p in (
        "abertura ação acessibilidade adaptação adequação adequações agroecologia águas "
        "ampliação antônio araújo área assistência áurea avaliação botânico brandão caiçaras "
        "canalização cândida capão cemitério céu complementação conceição construção contenção "
        "córrego córregos custódios detenção edificação edifício educação encosta estabilização "
        "execução espatódias fátima flávio fundação galpão gonçalves guimarães heliópolis "
        "imóvel implantação interseção interseções jatobá joão josé júlio laboratório ligação "
        "lourenço lúcia manacás manutenção marçola ministério negrão ônibus orgânicos "
        "otimização órgãos paraúnas pátio periféricos praça praças público reabilitação "
        "reconstrução redução referência regularização requalificação resíduos restauração "
        "revitalização ribeirão são saúde segurança serviços silêncio substituição timóteo "
        "tomás urbanização viária viário zínia zoobotânica ecológico betânia álvaro água sá "
        "grajaú onça "
    ).split()
}
MIUDAS = {"da", "de", "do", "das", "dos", "e", "com", "na", "no", "entre", "as", "a", "sobre"}


def nome_da_obra(texto: str) -> str:
    """O nome do cadastro em caixa normal: o lugar com maiúsculas e, depois, o serviço."""
    texto = re.sub(r"\s*-\s*O\.?P\.?\s.*$", "", texto)  # número do orçamento participativo
    texto = re.sub(r"\s*\([^)]*\)", "", texto).replace("DAGUA", "D'ÁGUA")
    # Código de contrato, tipo de contrato e origem do dinheiro não dizem que obra é.
    texto = re.sub(r"\s*-\s*(?:AJ-[\d/]+|PPP|TR \d+ ANOS|EMENDAS? .*)$|\s+PPP$", "", texto)

    def palavra(m: re.Match, nome: bool) -> str:
        if m.group() in SIGLAS:
            return m.group()
        if m.group() == "A" and nome and m.end() == len(m.string):  # Bairro Tupi A
            return "A"
        p = ACENTOS.get(simples(m.group()), m.group().lower())
        return p.capitalize() if nome and p not in MIUDAS else p

    lugar, *resto = [p.strip(" ,") for p in texto.split(" - ") if p.strip()]
    lugar = re.sub(r"[^\W\d_]+", lambda m: palavra(m, True), lugar)
    lugares = [bool(re.search(r"\b(?:BAIRRO|AV|AVENIDA|RUAS?|CARLOS)\b", p)) for p in resto]
    servico = ", ".join(
        re.sub(r"[^\W\d_]+", lambda m, eh=eh: palavra(m, eh), p)
        for p, eh in zip(resto, lugares, strict=True)
    )
    servico = _NOMES.sub(lambda m: _COMO[m.group().lower()], servico)
    return ": ".join(p for p in (lugar[:1].upper() + lugar[1:], servico) if p)


def obras(empreendimentos: list[dict[str, Any]], proj: Projecao) -> list[dict[str, Any]]:
    saida = []
    for f in empreendimentos:
        p = f["properties"]
        tipo = OBRAS.get(p["STATUS"])
        if not tipo or not f["geometry"]:
            continue
        pontos = [q for anel in linhas(f["geometry"]) for q in anel]
        xs, ys = [q[0] for q in pontos], [q[1] for q in pontos]
        x, y = proj(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2))
        saida.append(
            {
                "nome": nome_da_obra(p["NOME_PO"]),
                "tema": p["TEMATICA"] or "Outros",
                "regional": p["REGIONAL"],
                "situacao": tipo,
                "x": round(x, 1),
                "y": round(y, 1),
            }
        )
    if not any(o["situacao"] == "em_obra" for o in saida):
        raise DadosMudaram("nenhuma obra em execução: a situação mudou de nome?")
    return sorted(saida, key=lambda o: (o["situacao"], o["regional"], o["nome"]))


def baixar_balanco(cliente: ClienteEducado, recurso: str) -> list[dict[str, Any]]:
    url = f"{CKAN}/datastore_search?resource_id={recurso}&limit=10000"
    resposta = json.loads(cliente.obter(url, maximo=TAMANHO_MAXIMO))["result"]
    if len(resposta["records"]) != resposta["total"]:
        raise DadosMudaram("o balanço veio pela metade")
    return resposta["records"]


def montar(
    registros: dict[int, list[dict[str, Any]]], publicado_em: str, extraido_em: str
) -> dict[str, Any]:
    anos = {}
    for ano, r in registros.items():
        metas, fora = juntar(padronizar(r))
        anos[ano] = placar(metas)
    # `metas` e `fora` são do último ano, o mais novo.
    exatas = sum(m["feito"] >= m["previsto"] for m in metas)
    return {
        "fonte": "Prefeitura de Belo Horizonte, execução das metas físicas do PPAG",
        "url": PAGINA,
        "publicado_em": publicado_em,
        "extraido_em": extraido_em,
        "ano": ano,
        "anos": anos,
        "exatas": exatas,
        "fora": dict(fora),
        "metas": [para_o_site(m) for m in metas],
    }


def main() -> None:
    cliente = ClienteEducado()
    pacote = json.loads(cliente.obter(f"{CKAN}/package_show?id={CONJUNTO}"))["result"]
    recursos = balancos(pacote["resources"])
    dados = montar(
        {ano: baixar_balanco(cliente, r["id"]) for ano, r in recursos.items()},
        list(recursos.values())[-1]["last_modified"][:10],
        datetime.now(BRASILIA).date().isoformat(),
    )
    # A mesma projeção do Meu território, para os pontos caírem no mapa dele.
    proj = Projecao(camada(cliente, "TERRITORIO_GESTAO_COMPART")["features"])
    dados["obras"] = obras(camada(cliente, "EMPREENDIMENTOS_SUDECAP")["features"], proj)
    texto = json.dumps(dados, ensure_ascii=False, separators=(",", ":"))
    SAIDA.write_text(texto + "\n", "utf-8", newline="\n")
    print(dados["anos"], dados["fora"], f"{SAIDA.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
