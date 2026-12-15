"""Emendas estaduais: quem indicou, quem recebeu e para quê, em BH e em Minas.

Mesmo formato das Emendas Pix (pipeline/emendas.py), para o site usar as mesmas peças.
"""

from collections.abc import Callable
from typing import Any

from pipeline.emendas import _barras, _soma, _titulo, beneficiario

BH = "BELO HORIZONTE"

# Em BH, quem recebe diz mais pelo tipo: a Prefeitura ou o próprio Estado (escolas, polícia).
TIPOS = {
    "MUNICÍPIO": "Prefeitura",
    "FUNDO MUNICIPAL DE SAÚDE": "Saúde da Prefeitura",
    "FUNDO MUNICIPAL DE ASSISTÊNCIA SOCIAL": "Assistência social da Prefeitura",
    "CAIXA ESCOLAR": "Escolas estaduais",
    "ÓRGÃOS OU ENTIDADES PÚBLICAS": "Órgãos públicos",
    "ORGANIZAÇÃO DA SOCIEDADE CIVIL": "Organizações da sociedade civil",
    "CONSÓRCIO PÚBLICO": "Consórcios públicos",
}

# A fonte escreve sem acento; os blocos da Assembleia têm nome fixo.
NOMES = {"Avanca": "Avança", "Em": "em"}

Emenda = dict[str, Any]


def preparar(linhas: list[dict[str, Any]]) -> dict[str, Any]:
    """Uma entrada por instância, do ano mais recente."""
    if not linhas:
        return {}
    dados = max((linha["payload"] for linha in linhas), key=lambda p: p["ano"])
    todas = dados["emendas"]
    recortes = {"bh": [e for e in todas if e["cidade"].upper() == BH], "mg": todas}
    return {
        onde: {"ano": dados["ano"], **_resumir(onde, emendas)}
        for onde, emendas in recortes.items()
        if any(not e["impedida"] for e in emendas)
    }


def _resumir(onde: str, emendas: list[Emenda]) -> dict[str, Any]:
    valem = [e for e in emendas if not e["impedida"]]
    quem = {e["codigo"]: parlamentar(e) for e in valem}
    destino: Callable[[Emenda], str] = tipo if onde == "bh" else cidade
    parte_do_destino: Callable[[Emenda], str] = (
        (lambda e: _titulo(e["beneficiario"])) if onde == "bh" else (lambda e: quem[e["codigo"]])
    )
    return {
        "total": _soma(valem),
        "pago": sum(e["pago"] for e in valem),
        "impedido": _soma([e for e in emendas if e["impedida"]]),
        "quem": [
            {**barra, "nome": quem[barra["nome"]]}
            for barra in _barras(valem, lambda e: e["codigo"], area if onde == "bh" else cidade)
        ],
        "destino": _barras(valem, destino, parte_do_destino),
        "areas": _barras(valem, area),
    }


def parlamentar(e: Emenda) -> str:
    """ "BLOCO MINAS EM FRENTE" → "Bloco Minas em Frente"."""
    return " ".join(NOMES.get(p, p) for p in _titulo(e["parlamentar"]).split())


def tipo(e: Emenda) -> str:
    return TIPOS.get(e["tipo"].upper(), e["tipo"].capitalize() or "Não informado")


def cidade(e: Emenda) -> str:
    return beneficiario(e["cidade"], "MG") if e["cidade"] else "Sem cidade"


def area(e: Emenda) -> str:
    """ "SEGURANÇA PÚBLICA" → "Segurança pública"."""
    return e["area"].capitalize() if e["area"] else "Não informada"
