"""Pagamentos da Prefeitura de BH: do resumo do conector ao que o site mostra."""

import re
from typing import Any

# Quem todo mundo conhece por outro nome.
NOMES = {
    "04.398.505": "Consórcio das empresas de ônibus",
    "17.209.891": "Santa Casa",
    "33.224.254": "MGS",
    "18.720.938": "Fundep",
    "22.012.907": "Hospital Célio de Castro",
    "19.843.929": "Fhemig",
    "13.025.354": "Hospital São Francisco de Assis",
    "17.200.429": "Fundação Benjamin Guimarães (Hospital da Baleia)",
    "17.513.235": "Associação Mário Penna",
    "17.178.203": "Feluma",
    "17.214.743": "Associação Evangélica Beneficente",
    "23.921.007": "SPE Saúde Primária",
    "25.459.256": "Fais",
    "11.292.024": "ONM Health",
    "15.126.437": "Ebserh",
    "16.543.194": "Inova BH",
    "24.915.546": "BH Iluminação Pública",
    "06.981.180": "Cemig",
    "16.513.178": "Unimed-BH",
}
_SOBRA = re.compile(r"(\s+(S/?A|S\.A\.?|LTDA\.?|ME|EPP|EIRELI|SPE))+$")
_MINUSCULAS = {"de", "da", "do", "das", "dos", "e", "em"}
PARTES_A_MOSTRAR = 4
# A fonte escreve sem acento.
_ACENTOS = {
    "gestao": "gestão", "sao": "são",
    "agencia": "agência", "alianca": "aliança", "beneficios": "benefícios", "caritas": "cáritas",
    "comercio": "comércio", "comunitario": "comunitário", "consorcio": "consórcio",
    "laboratorio": "laboratório", "macaubas": "macaúbas", "medico": "médico",
    "medicos": "médicos", "missionarias": "missionárias", "paroquia": "paróquia",
    "servico": "serviço", "servicos": "serviços", "texteis": "têxteis", "uniao": "união",
}  # fmt: skip


def preparar(linhas: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not linhas:
        return None
    dados = max((linha["payload"] for linha in linhas), key=lambda p: p["ano"])
    return {
        "ano": dados["ano"],
        "ate": dados["dias"][0]["dia"],
        "dias": [_dia(d) for d in dados["dias"]],
        "empresas": [
            {
                "nome": nome(e["cnpj"], e["nome"]),
                "valor": e["valor"],
                "partes": _areas(e["areas"]),
            }
            for e in dados["empresas"]
        ],
    }


def _dia(dia: dict[str, Any]) -> dict[str, Any]:
    partes = [{"nome": nome(e["cnpj"], e["nome"]), "valor": e["valor"]} for e in dia["empresas"]]
    resto = dia["valor"] - sum(p["valor"] for p in partes)
    if partes and resto > dia["valor"] * 0.01:
        partes.append({"nome": "Todos os outros pagamentos", "valor": resto})
    return {"dia": dia["dia"], "valor": dia["valor"], "partes": partes}


def _areas(areas: dict[str, float]) -> list[dict[str, Any]]:
    partes = sorted(areas.items(), key=lambda a: -a[1])[:PARTES_A_MOSTRAR]
    total = sum(areas.values())
    return [{"nome": n.capitalize(), "valor": v} for n, v in partes if v > total * 0.01]


def nome(cnpj: str, oficial: str) -> str:
    if cnpj in NOMES:
        return NOMES[cnpj]
    limpo = _SOBRA.sub("", oficial.upper())
    palavras = (_acentuar(p) for p in limpo.lower().split())
    return " ".join(p if p in _MINUSCULAS else p.capitalize() for p in palavras)


def _acentuar(palavra: str) -> str:
    return re.sub("coes$", "ções", re.sub("cao$", "ção", _ACENTOS.get(palavra, palavra)))
