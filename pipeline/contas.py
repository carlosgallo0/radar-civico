"""Contas públicas: dos relatórios do Siconfi ao que o site mostra."""

from typing import Any

# IBGE, estimativa de 1º/7/2026. Atualizar uma vez por ano.
POPULACAO = {"bh": 2_415_451, "mg": 21_460_311, "br": 214_211_951}

MESES = (
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
)  # fmt: skip

# Só os nomes oficiais que não se explicam sozinhos.
NOMES = {
    "Legislativa": "Legislativo",
    "Judiciária": "Justiça",
    "Essencial à Justiça": "MP, defensoria e advocacia",
    "Previdência Básica": "INSS",
    "Previdência do Regime Estatutário": "Servidores aposentados e pensionistas",
    "Assistência Hospitalar e Ambulatorial": "Hospitais e ambulatórios",
    "Atenção Básica": "Postos e atenção básica",
    "Suporte Profilático e Terapêutico": "Remédios e vacinas",
    "Infra-Estrutura Urbana": "Infraestrutura urbana",
    "Transferências": "Repasses a estados e cidades",
    "Transferências para a Educação Básica": "Repasses para a educação básica",
}
ENCARGOS = "Encargos Especiais"
_DIVIDA = ("Serviço da Dívida", "Refinanciamento da Dívida")
PARTES_A_MOSTRAR = 4

# Do que é feita a dívida. O que faltar para o total vira "Outras dívidas".
COMPOSICAO = {
    "DividaMobiliariaDoTnInternaEmMercado": "Títulos no mercado brasileiro",
    "DividaMobiliariaDoTnInternaEmCarteiraBCB": "Títulos no Banco Central",
    "DividaMobiliariaExterna": "Títulos no exterior",
    "RGF2ReestruturacaoDaDividaDeEstadosEMunicipios": "Dívida renegociada com a União",
    "RGF2EmprestimosInternos": "Empréstimos no Brasil",
    "RGF2EmprestimosExternos": "Empréstimos no exterior",
    "RGF2ParcelamentoERenegociacaoDeDividas": "Parcelamentos",
    "PrecatoriosPosterioresA05052000VencidosENaoPagos": "Precatórios vencidos",
}

# De onde vem o dinheiro.
ORIGENS = {
    "Impostos e taxas": ("ReceitaTributaria",),
    "Contribuições": ("ReceitaDeContribuicoes",),
    "Repasses da União": (
        "TransferenciasCorrentesDaUniaoEDeSuasEntidades",
        "TransferenciasDeCapitalDaUniaoEDeSuasEntidades",
    ),
    "Repasses do Estado": (
        "TransferenciasCorrentesDosEstadosEDoDistritoFederalEDeSuasEntidades",
        "TransferenciasDeCapitalDosEstadosEDoDistritoFederalEDeSuasEntidades",
    ),
    "Fundeb, para a educação": ("TransferenciasCorrentesDeOutrasInstituicoesPublicas",),
    "Aplicações e patrimônio": ("ReceitaPatrimonial",),
    "Serviços e produção": ("ReceitaDeServicos", "ReceitaIndustrial", "ReceitaAgropecuaria"),
    "Empréstimos": ("ReceitasDeOperacoesDeCredito",),
    "Venda de bens": ("AlienacaoDeBens",),
}
TRIBUTOS = {
    "ICMSLiquidoExcetoTransferenciasEFUNDEB": "ICMS",
    "IPVALiquidoExcetoTransferenciasEFUNDEB": "IPVA",
    "ITCDLiquidoExcetoTransferenciasEFUNDEB": "ITCD, sobre heranças e doações",
    "ISSLiquidoExcetoTransferenciasEFUNDEB": "ISS, sobre serviços",
    "IPTULiquidoExcetoTransferenciasEFUNDEB": "IPTU",
    "ITBILiquidoExcetoTransferenciasEFUNDEB": "ITBI, na compra de imóveis",
    "IRRFLiquidoExcetoTransferenciasEFUNDEB": "Imposto de renda dos servidores",
    "OutrasReceitasTributarias": "Taxas e outros",
}
TOTAL_DOS_TRIBUTOS = "ReceitaTributariaLiquidaExcetoTransferenciasEFUNDEB"
CONTRIBUICOES = {
    "ContribuicaoEmpregadoresETrabalhadoresParaSeguridadeSocial": "INSS",
    "ContribuicoesParaPISPASEP": "PIS/Pasep",
}


def preparar(linhas: list[dict[str, Any]]) -> dict[str, Any]:
    """Uma entrada por instância: `bh`, `mg` e `br`."""
    return {linha["payload"]["ente"]: preparar_ente(linha["payload"]) for linha in linhas}


def preparar_ente(dados: dict[str, Any]) -> dict[str, Any]:
    ente, rreo, rgf = dados["ente"], dados["rreo"], dados["rgf"]
    ate = rgf["quadrimestre"] * 4
    return {
        "orcamento": {
            "ano": rreo["ano"],
            "mes": MESES[rreo["bimestre"] * 2 - 1],
            "corrido": rreo["bimestre"] / 6,
            "linhas": _orcamento(ente, dados["contas"], dados["contas_do_ano_anterior"]),
            "venda_de_bens": dados["contas"].get("AlienacaoDeBens", {}).get("realizado", 0),
        },
        "origens": preparar_origens(dados),
        "areas": preparar_areas(dados["areas"]),
        "folha": {
            **dados["folha"],
            "ano": rgf["ano"],
            "mes": MESES[ate - 1],
            "antes": dados["folha_antes"],
        },
        "divida": {
            **preparar_divida(dados["divida"], POPULACAO[ente]),
            "ano": rgf["ano"],
            "mes": MESES[ate - 1],
        },
    }


def _orcamento(ente: str, contas: dict, antes: dict | None) -> list[dict[str, Any]]:
    agora, passado = _resumo(ente, contas), _resumo(ente, antes) if antes else {}
    return [
        {
            "nome": nome,
            **valores,
            "antes": passado[nome]["realizado"] if nome in passado else None,
        }
        for nome, valores in agora.items()
    ]


def _resumo(ente: str, contas: dict[str, dict[str, float]]) -> dict[str, dict[str, float]]:
    """Na União, sem a dívida: ela toma emprestado para pagar o que vence, e a conta incha."""
    receita, despesa = (
        "ReceitasExcetoIntraOrcamentarias",
        contas["DespesasExcetoIntraOrcamentarias"],
    )
    if ente == "br":
        receita = "ReceitasCorrentes"
        juros, amortizacao = contas["JurosEEncargosDaDivida"], contas["AmortizacaoDaDivida"]
        despesa = {campo: v - juros[campo] - amortizacao[campo] for campo, v in despesa.items()}
    return {
        "Arrecadou": contas[receita],
        "Gastou": despesa,
        "Investiu": contas["Investimentos"],
    }


def preparar_origens(dados: dict[str, Any]) -> dict[str, Any] | None:
    """De onde veio o dinheiro, da maior fonte para a menor."""
    receitas = dados.get("receitas")
    if not receitas:
        return None  # lido antes de o conector trazer a receita aberta
    uniao = dados["ente"] == "br"
    # Na União, sem empréstimo e venda de bens, como em "Arrecadou".
    total = _resumo(dados["ente"], dados["contas"])["Arrecadou"]["realizado"]
    tributos = dados["tributos"]
    partes = {"Impostos e taxas": _abrir(receitas["ReceitaTributaria"], tributos, TRIBUTOS)}
    if uniao:
        partes["Contribuições"] = _abrir(
            receitas.get("ReceitaDeContribuicoes", 0), tributos, CONTRIBUICOES, "Cofins e outras"
        )
    fontes = []
    for origem, codigos in ORIGENS.items():
        valor = sum(receitas.get(c, 0) for c in codigos)
        de_fora = uniao and origem in ("Empréstimos", "Venda de bens")
        if valor >= total * 0.01 and not de_fora:
            fontes.append(
                {"nome": origem, "valor": valor, "divida": False, "partes": partes.get(origem, [])}
            )
    fontes.sort(key=lambda f: -f["valor"])
    outras = total - _soma(fontes)
    if outras > 0:
        fontes.append({"nome": "Outras fontes", "valor": outras, "divida": False, "partes": []})
    bruto = tributos.get(TOTAL_DOS_TRIBUTOS, 0)
    icms = tributos.get("ICMSLiquidoExcetoTransferenciasEFUNDEB", 0)
    return {"fontes": fontes, "icms": icms / bruto if icms and bruto else None}


def _abrir(
    total: float, valores: dict[str, float], nomes: dict[str, str], resto: str | None = None
) -> list[dict[str, Any]]:
    """As partes de uma receita, se somarem o total dela (ou se houver nome para o resto)."""
    partes = [{"nome": n, "valor": valores[c]} for c, n in nomes.items() if valores.get(c, 0) > 0]
    falta = total - _soma(partes)
    if resto and partes and falta > 0:
        partes.append({"nome": resto, "valor": falta})
        falta = 0
    if not partes or abs(falta) > total * 0.01:
        return []
    return sorted(partes, key=lambda p: -p["valor"])


def preparar_areas(areas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Da maior para a menor, com a dívida separada dos outros encargos."""
    prontas = []
    for area in areas:
        if area["nome"] != ENCARGOS:
            prontas.append(_area(nome(area["nome"]), area["valor"], area["partes"]))
            continue
        divida = [p for p in area["partes"] if p["nome"].startswith(_DIVIDA)]
        resto = [p for p in area["partes"] if not p["nome"].startswith(_DIVIDA)]
        if divida:
            prontas.append(_area("Dívida", _soma(divida), divida, divida=True))
        repassa = any(p["nome"].startswith("Transferências") for p in resto)
        rotulo = "Repasses e outros encargos" if repassa else "Outros encargos"
        if not area["partes"]:
            rotulo = "Dívida e outros encargos"  # sem as partes, não dá para separar
        prontas.append(_area(rotulo, area["valor"] - _soma(divida), resto))
    return sorted((a for a in prontas if a["valor"] > 0), key=lambda a: -a["valor"])


def _area(titulo: str, valor: float, partes: list, divida: bool = False) -> dict[str, Any]:
    return {"nome": titulo, "valor": valor, "divida": divida, "partes": _partes(partes)}


def _partes(partes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """As maiores; o resto vira "Outros". Uma parte que é quase tudo não explica nada."""
    boas, outros, total = [], 0.0, _soma(partes)
    for parte in sorted(partes, key=lambda p: -p["valor"]):
        if (
            parte["nome"].endswith(("Demais Subfunções", "Outros Encargos Especiais"))
            or parte["valor"] < total * 0.01
            or len(boas) == PARTES_A_MOSTRAR
        ):
            outros += parte["valor"]
        else:
            boas.append({"nome": nome(parte["nome"]), "valor": parte["valor"]})
    if outros > 0:
        boas.append({"nome": "Outros", "valor": outros})
    explica = len(boas) > 1 and max(p["valor"] for p in boas) < total * 0.98
    return boas if explica else []


def nome(oficial: str) -> str:
    """Os nomes vêm com Todas As Palavras em maiúscula, e alguns com o código da área."""
    if oficial in NOMES:
        return NOMES[oficial]
    if oficial.startswith("FU"):
        oficial = oficial.split(" - ", 1)[-1]
    return oficial[:1] + oficial[1:].lower()


def preparar_divida(divida: dict[str, float], populacao: int) -> dict[str, Any]:
    bruta, liquida = divida["DividaConsolidada"], divida["DividaConsolidadaLiquida"]
    partes = [
        {"nome": rotulo, "valor": divida[conta]}
        for conta, rotulo in COMPOSICAO.items()
        if divida.get(conta, 0) > 0
    ]
    outras = bruta - _soma(partes)
    if outras > bruta * 0.001:
        partes.append({"nome": "Outras dívidas", "valor": outras})
    receita = divida.get("ReceitaCorrenteLiquidaAjustadaParaCalculoDosLimitesDeEndividamento")
    limite = divida.get("LimiteDefinidoPorResolucaoDoSenadoFederal")  # a União não tem
    return {
        "bruta": bruta,
        "liquida": liquida,
        "por_habitante": bruta / populacao,
        "percentual": divida["PercentualDaDCLSobreARCL"],
        "limite": limite / receita * 100 if limite and receita else None,
        "partes": sorted(partes, key=lambda p: -p["valor"]),
    }


def _soma(partes: list[dict[str, Any]]) -> float:
    return sum(p["valor"] for p in partes)
