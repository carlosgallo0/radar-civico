"""Contas públicas de BH, de Minas e da União (Siconfi, do Tesouro Nacional).

Dois relatórios que a Lei de Responsabilidade Fiscal obriga cada governo a publicar:
RREO, a cada dois meses (quanto entrou e para onde foi), e RGF, a cada quatro (folha e dívida).
"""

import json
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta, timezone
from typing import Any
from urllib.parse import quote, urlencode

from connectors.base import Item, RawItem
from connectors.http import ClienteEducado

BASE = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt"
BRASILIA = timezone(timedelta(hours=-3))

# Instância do Radar → código do Siconfi e nome.
ENTES = {
    "bh": ("3106200", "Belo Horizonte"),
    "mg": ("31", "Minas Gerais"),
    "br": ("1", "Brasil"),
}

# Uma entrega atrasa às vezes; mais que isso, algo mudou.
MAXIMO_DE_PERIODOS = 4
ANOS_DE_HISTORICO = 4

# As 28 áreas em que a lei divide o gasto. No relatório, as subáreas vêm logo depois da sua.
FUNCOES = {
    "Legislativa", "Judiciária", "Essencial à Justiça", "Administração", "Defesa Nacional",
    "Segurança Pública", "Relações Exteriores", "Assistência Social", "Previdência Social",
    "Saúde", "Trabalho", "Educação", "Cultura", "Direitos da Cidadania", "Urbanismo",
    "Habitação", "Saneamento", "Gestão Ambiental", "Ciência e Tecnologia", "Agricultura",
    "Organização Agrária", "Indústria", "Comércio e Serviços", "Comunicações", "Energia",
    "Transporte", "Desporto e Lazer", "Encargos Especiais",
}  # fmt: skip

_CONTAS = {
    "ReceitasExcetoIntraOrcamentarias", "ReceitasCorrentes", "AlienacaoDeBens",
    "DespesasExcetoIntraOrcamentarias", "JurosEEncargosDaDivida", "AmortizacaoDaDivida",
    "Investimentos",
}  # fmt: skip
_OBRIGATORIAS = _CONTAS - {"AlienacaoDeBens"}
_PREVISTO = ("PREVISÃO ATUALIZADA", "DOTAÇÃO ATUALIZADA")
_REALIZADO = ("Até o Bimestre", "DESPESAS LIQUIDADAS ATÉ O BIMESTRE")

_FOLHA = {
    "percentual": "DespesaComPessoalTotal",
    "maximo": "LimiteMaximoDespesaComPessoalTotal",
    "prudencial": "LimitePrudencialDespesaComPessoalTotal",
    "alerta": "LimiteDeAlertaDespesaComPessoalTotal",
}

# De onde vem o dinheiro. O que faltar para o total vira "outras fontes" na hora de mostrar.
_RECEITAS = {
    "ReceitaTributaria", "ReceitaDeContribuicoes", "ReceitaPatrimonial", "ReceitaAgropecuaria",
    "ReceitaIndustrial", "ReceitaDeServicos", "ReceitasDeOperacoesDeCredito", "AlienacaoDeBens",
    "TransferenciasCorrentesDaUniaoEDeSuasEntidades",
    "TransferenciasDeCapitalDaUniaoEDeSuasEntidades",
    "TransferenciasCorrentesDosEstadosEDoDistritoFederalEDeSuasEntidades",
    "TransferenciasDeCapitalDosEstadosEDoDistritoFederalEDeSuasEntidades",
    "TransferenciasCorrentesDeOutrasInstituicoesPublicas",
}  # fmt: skip

Linhas = list[dict[str, Any]]


class SiconfiMudou(Exception):
    """O relatório chegou, mas falta nele um número que sempre esteve lá."""


class ConectorSiconfi:
    def __init__(self, name: str, cliente: ClienteEducado):
        self.name = name
        self._cliente = cliente

    def fetch(self, since: datetime) -> list[RawItem]:
        # `since` não é usado: interessa o último relatório de cada governo.
        hoje = datetime.now(UTC).astimezone(BRASILIA).date()
        return [
            RawItem(source_id=self.name, url=endereco(codigo), payload=self._ler(ente, hoje))
            for ente, (codigo, _) in ENTES.items()
        ]

    def parse(self, raw: RawItem) -> list[Item]:
        nome = ENTES[raw.payload["ente"]][1]
        return [
            Item(
                source_id=raw.source_id,
                tipo="indicador",
                titulo=f"Contas públicas: {nome}",
                url=raw.url,
            )
        ]

    def _ler(self, ente: str, hoje: date) -> dict[str, Any]:
        codigo = ENTES[ente][0]
        ano, bimestre, orcamento, areas = self._mais_recente(
            periodos(hoje, meses=2), lambda a, b: [self._rreo(codigo, a, b, n) for n in (1, 2)]
        )
        ano_rgf, quadrimestre, pessoal, divida = self._mais_recente(
            periodos(hoje, meses=4), lambda a, q: [self._rgf(codigo, a, q, n) for n in (1, 2)]
        )
        folha = ler_folha(pessoal)
        if not folha:
            raise SiconfiMudou(f"{ente}: relatório sem a folha de pagamento")
        antes = self._rreo(codigo, ano - 1, bimestre, 1)
        historico = {
            passado: ler_folha(self._rgf(codigo, passado, 3, 1))
            for passado in range(ano_rgf - ANOS_DE_HISTORICO, ano_rgf)
        }
        contas = ler_contas(orcamento)
        return {
            "ente": ente,
            # Separa uma leitura da outra, mesmo quando o relatório volta a ser igual.
            "lido_em": hoje.isoformat(),
            "rreo": {"ano": ano, "bimestre": bimestre},
            "contas": contas,
            "contas_do_ano_anterior": ler_contas(antes) if antes else None,
            "receitas": ler_receitas(orcamento),
            "tributos": ler_tributos(self._rreo(codigo, ano, bimestre, 3), bimestre),
            "areas": ler_areas(areas, contas["DespesasExcetoIntraOrcamentarias"]["realizado"]),
            "rgf": {"ano": ano_rgf, "quadrimestre": quadrimestre},
            "folha": folha,
            "folha_antes": [
                {"ano": passado, "percentual": f["percentual"]}
                for passado, f in historico.items()
                if f
            ],
            "divida": ler_divida(divida, quadrimestre),
        }

    def _mais_recente(self, candidatos: Iterator[tuple[int, int]], buscar) -> tuple:
        for ano, n in candidatos:
            relatorios = buscar(ano, n)
            if all(relatorios):
                return ano, n, *relatorios
        raise SiconfiMudou("Nenhum relatório recente")

    def _rreo(self, codigo: str, ano: int, bimestre: int, anexo: int) -> Linhas:
        return self._linhas(
            "rreo",
            an_exercicio=ano,
            nr_periodo=bimestre,
            co_tipo_demonstrativo="RREO",
            no_anexo=f"RREO-Anexo {anexo:02}",
            id_ente=codigo,
        )

    def _rgf(self, codigo: str, ano: int, quadrimestre: int, anexo: int) -> Linhas:
        return self._linhas(
            "rgf",
            an_exercicio=ano,
            in_periodicidade="Q",
            nr_periodo=quadrimestre,
            co_tipo_demonstrativo="RGF",
            no_anexo=f"RGF-Anexo {anexo:02}",
            co_poder="E",
            id_ente=codigo,
        )

    def _linhas(self, relatorio: str, **filtros: Any) -> Linhas:
        url = f"{BASE}/{relatorio}?{urlencode(filtros, quote_via=quote)}"
        resposta = json.loads(self._cliente.obter(url))
        if resposta.get("hasMore"):
            raise SiconfiMudou(f"Relatório veio pela metade: {url}")
        return resposta["items"]


def endereco(codigo: str) -> str:
    """Um por governo, e sempre o mesmo: é a lista do que ele já entregou."""
    return f"{BASE}/extrato_entregas?id_ente={codigo}"


def periodos(hoje: date, meses: int) -> Iterator[tuple[int, int]]:
    """(ano, período) dos que já acabaram, do mais novo para o mais velho."""
    no_ano = 12 // meses
    corrido = hoje.year * no_ano + (hoje.month - 1) // meses
    for passo in range(1, MAXIMO_DE_PERIODOS + 1):
        ano, n = divmod(corrido - passo, no_ano)
        yield ano, n + 1


def ler_contas(linhas: Linhas) -> dict[str, dict[str, float]]:
    """Receita, despesa e investimento: o previsto para o ano e o realizado até agora."""
    contas: dict[str, dict[str, float]] = {}
    for linha in linhas:
        if linha["cod_conta"] not in _CONTAS or linha["valor"] is None:
            continue
        for campo, colunas in (("previsto", _PREVISTO), ("realizado", _REALIZADO)):
            if linha["coluna"].startswith(colunas):
                contas.setdefault(linha["cod_conta"], {})[campo] = linha["valor"]
    for conta in _OBRIGATORIAS:
        if contas.get(conta, {}).keys() != {"previsto", "realizado"}:
            raise SiconfiMudou(f"Orçamento sem {conta}")
    return contas


def ler_receitas(linhas: Linhas) -> dict[str, float]:
    """O que entrou até agora, por origem."""
    receitas = {
        linha["cod_conta"]: linha["valor"]
        for linha in linhas
        if linha["cod_conta"] in _RECEITAS
        and linha["coluna"].startswith("Até o Bimestre")
        and linha["valor"] is not None
    }
    if "ReceitaTributaria" not in receitas:
        raise SiconfiMudou("Orçamento sem a receita de impostos")
    return receitas


def ler_tributos(linhas: Linhas, bimestre: int) -> dict[str, float]:
    """Imposto por imposto, somando os meses do ano.

    O relatório traz 12 meses: <MR> é o último, <MR-1> o anterior, e assim por diante.
    Nos estados, vem antes de descontar a parte das cidades e do Fundeb.
    """
    meses = {"<MR>", *(f"<MR-{n}>" for n in range(1, bimestre * 2))}
    tributos: dict[str, float] = {}
    for linha in linhas:
        if linha["coluna"] in meses and linha["valor"] is not None:
            conta = linha["cod_conta"]
            tributos[conta] = tributos.get(conta, 0) + linha["valor"]
    return tributos


def ler_areas(linhas: Linhas, total: float) -> list[dict[str, Any]]:
    """O gasto por área (função) e subárea (subfunção), sem o que um órgão paga a outro."""
    areas: list[dict[str, Any]] = []
    for linha in linhas:
        if (
            not linha["coluna"].startswith("DESPESAS LIQUIDADAS ATÉ O BIMESTRE")
            or not linha["rotulo"].endswith("Exceto Intra-Orçamentárias")
            or linha["valor"] is None
        ):
            continue
        nova = {"nome": linha["conta"], "valor": linha["valor"]}
        if linha["conta"] in FUNCOES:
            areas.append({**nova, "partes": []})
        elif areas and not linha["conta"].startswith(("DESPESAS", "TOTAL")):
            areas[-1]["partes"].append(nova)
    if not _confere(areas, total):
        raise SiconfiMudou("A soma das áreas não bate com o total gasto")
    for area in areas:
        if not _confere(area["partes"], area["valor"]):
            area["partes"] = []
    return areas


def _confere(partes: list[dict[str, Any]], total: float) -> bool:
    return abs(sum(p["valor"] for p in partes) - total) <= abs(total) * 0.01


def ler_folha(linhas: Linhas) -> dict[str, float] | None:
    """Folha do Executivo em 12 meses e os limites, em % da receita."""
    folha: dict[str, float] = {}
    for linha in linhas:
        # Fora disso são consórcios e, na União, a folha do DF e dos antigos territórios.
        if linha["rotulo"] not in ("Padrão", "União") or linha["valor"] is None:
            continue
        if linha["cod_conta"] == _FOLHA["percentual"] and linha["coluna"].upper() == "VALOR":
            folha["valor"] = linha["valor"]
        for campo, conta in _FOLHA.items():
            if linha["cod_conta"] == conta and linha["coluna"].startswith("%"):
                folha[campo] = linha["valor"]
    return folha if folha.keys() == {"valor", *_FOLHA} else None


def ler_divida(linhas: Linhas, quadrimestre: int) -> dict[str, float]:
    """Todas as linhas da dívida, com o nome que o Tesouro dá a cada uma."""
    divida = {
        linha["cod_conta"]: linha["valor"]
        for linha in linhas
        if linha["coluna"] == f"Até o {quadrimestre}º Quadrimestre" and linha["valor"] is not None
    }
    for conta in ("DividaConsolidada", "DividaConsolidadaLiquida", "PercentualDaDCLSobreARCL"):
        if conta not in divida:
            raise SiconfiMudou(f"Dívida sem {conta}")
    return divida
