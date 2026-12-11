import json
from datetime import UTC, datetime
from urllib.parse import parse_qs, urlsplit

import pytest

from connectors import gasto_bh
from connectors.gasto_bh import ConectorGastoBH, GastoMudou, resumir
from pipeline import banco, exportar, fontes, gasto

SERVICO, SALARIO = "39 - OUTROS SERVIÇOS", "11 - VENCIMENTOS"
EMPRESA, PREFEITURA, PESSOA = "01.234.567/0001-89", "18.715.383/0001-40", "574.***.76*-**"


def linha(dia="2026-12-09", nome="OBRAS BOAS LTDA", documento=EMPRESA, elemento=SERVICO,
          funcao="10 - SAÚDE", pago="0.0", resto="0.0"):  # fmt: skip
    return f'{dia}T00:00:00,"{nome}",{documento},{elemento},{funcao},{pago},{resto}'


LINHAS = [
    linha(pago="1000000.0"),
    linha(pago="300000.0", documento="01.234.567/0002-60", funcao="10 - Saúde"),
    linha(resto="200000.0", funcao="15 - URBANISMO", dia="2026-12-08"),
    linha(pago="400000.0", nome="FULANO DE TAL", documento=PESSOA),
    linha(pago="900000.0", nome="MUNICIPIO DE BELO HORIZONTE", documento=PREFEITURA),
    linha(pago="700000.0", elemento=SALARIO),
    linha(pago="-70.96", dia="2026-08-01", documento=PESSOA),
]
RECURSOS = [
    {"name": "2025 Despesas Orçamentárias", "id": "velho", "datastore_active": True},
    {"name": "2026 Despesas Orçamentárias", "id": "novo", "datastore_active": True},
    {"name": "Dicionário de dados", "id": "x", "datastore_active": False},
]


class Cliente:
    def __init__(self, linhas=LINHAS, total=None):
        self.linhas, self.total, self.recursos = linhas, total, []

    def obter(self, url):
        q = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        if "package_show" in url:
            return json.dumps({"result": {"resources": RECURSOS}}).encode()
        self.recursos.append(q["resource_id"])
        inicio = int(q["offset"])
        parte = self.linhas[inicio : inicio + int(q["limit"])]
        total = len(self.linhas) if self.total is None else self.total
        texto = "".join(f"{x}\n" for x in parte)
        return json.dumps({"result": {"records": texto, "total": total}}).encode()


def ler(cliente=None):
    [raw] = ConectorGastoBH("gasto_bh", cliente or Cliente()).fetch(datetime.now(UTC))
    return raw.payload


def test_le_o_ano_mais_novo():
    cliente = Cliente()
    assert ler(cliente)["ano"] == 2026
    assert set(cliente.recursos) == {"novo"}


def test_soma_por_dia_e_por_empresa():
    dados = ler()
    assert [(d["dia"], d["valor"]) for d in dados["dias"]] == [
        ("2026-12-09", 3300000), ("2026-12-08", 200000),
    ]  # fmt: skip
    # Só a empresa, com a filial junto, e sem salário.
    assert dados["empresas"] == [
        {"cnpj": "01.234.567", "nome": "OBRAS BOAS LTDA", "valor": 1500000,
         "areas": {"SAÚDE": 1300000, "URBANISMO": 200000}},
    ]  # fmt: skip


def test_nome_de_cidadao_nunca_e_guardado():
    assert "FULANO" not in json.dumps(ler())


def test_le_todas_as_paginas(monkeypatch):
    monkeypatch.setattr(gasto_bh, "POR_PAGINA", 3)
    assert ler()["dias"][0]["valor"] == 3300000


def test_arquivo_que_muda_no_meio_avisa():
    with pytest.raises(GastoMudou, match="Vieram 7"):
        ler(Cliente(total=9))


def test_arquivo_vazio_avisa():
    with pytest.raises(GastoMudou):
        resumir([])


def test_pronto_para_o_site():
    pronto = gasto.preparar([{"payload": ler()}])
    assert (pronto["ano"], pronto["ate"]) == (2026, "2026-12-09")
    assert pronto["dias"][0]["partes"] == [
        {"nome": "Obras Boas", "valor": 1300000},
        {"nome": "Todos os outros pagamentos", "valor": 2000000},
    ]
    assert [p["nome"] for p in pronto["empresas"][0]["partes"]] == ["Saúde", "Urbanismo"]
    assert gasto.preparar([]) is None


def test_nomes():
    assert gasto.nome("17.209.891", "SANTA CASA DE MISERICORDIA") == "Santa Casa"
    assert gasto.nome("x", "VINA EQUIPAMENTOS E CONSTRUCOES LTDA") == (
        "Vina Equipamentos e Construções"
    )


def test_do_banco_ao_site(conn):
    fontes.sincronizar(conn, fontes.carregar())
    conector = ConectorGastoBH("gasto_bh", Cliente())
    raws = conector.fetch(datetime.now(UTC))
    banco.gravar(conn, raws, [item for raw in raws for item in conector.parse(raw)])
    assert exportar.ler(conn)["gasto"]["ano"] == 2026
