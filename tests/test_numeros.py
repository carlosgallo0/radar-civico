import json
from datetime import UTC, date, datetime

import pytest

from connectors import bcb, ibge
from pipeline import exportar

HOJE = date(2026, 12, 11)
SELIC = [
    {"data": "09/12/2026", "valor": "13.75"},
    {"data": "11/12/2026", "valor": "13.75"},
    {"data": "27/01/2027", "valor": "14.25"},
]


def linha(nivel, codigo, valor, periodo="3º trimestre 2026", codigo_do_periodo="202603"):
    return {
        "NC": nivel, "D1C": codigo, "V": valor, "D3N": periodo, "D3C": codigo_do_periodo,
    }  # fmt: skip


DESEMPREGO = [linha("1", "1", "5.2"), linha("3", "31", "4.0"), linha("6", "3106200", "4.2")]


class Cliente:
    def __init__(self, resposta):
        self.resposta = resposta
        self.pedidos = []

    def obter(self, url):
        self.pedidos.append(url)
        return json.dumps(self.resposta).encode()


def test_selic_ignora_o_futuro():
    assert bcb.ultimo(SELIC, HOJE) == (HOJE, 13.75)


@pytest.mark.parametrize("resposta", [[], [{"data": "x", "valor": "1"}], {"erro": "manutenção"}])
def test_serie_quebrada_avisa(resposta):
    with pytest.raises(bcb.SerieMudou):
        bcb.ultimo(resposta, HOJE)


def test_conector_do_banco_central():
    hoje = datetime.now(UTC)
    cliente = Cliente([{"data": f"{hoje:%d/%m/%Y}", "valor": "5.7344"}])
    cliente.resposta.insert(0, {"data": "01/01/2020", "valor": "4"})
    conector = bcb.ConectorBcb("bcb_sgs", cliente)
    selic, dolar = conector.fetch(hoje)
    assert dolar.payload["indicador"] == "dolar"
    assert "dataInicial" in cliente.pedidos[0]
    [item] = conector.parse(selic)
    assert (item.tipo, item.titulo) == ("indicador", "Taxa Selic")


def test_desemprego_por_lugar():
    assert ibge.ler_tabela(DESEMPREGO) == {
        "referencia": "3º trimestre 2026", "valores": {"br": 5.2, "mg": 4.0, "bh": 4.2},
    }  # fmt: skip


def test_lugar_sem_numero_fica_de_fora():
    assert ibge.ler_tabela([linha("1", "1", "5.2"), linha("3", "31", "...")])["valores"] == {
        "br": 5.2
    }


@pytest.mark.parametrize(
    "linhas",
    [
        [],
        [linha("1", "1", "...")],
        [linha("9", "9", "1")],
        [linha("1", "1", "5", "2025", "202503"), linha("1", "1", "...")],
    ],
)
def test_tabela_quebrada_avisa(linhas):
    with pytest.raises(ibge.TabelaMudou):
        ibge.ler_tabela(linhas)


def test_conector_do_ibge():
    cliente = Cliente(DESEMPREGO)
    conector = ibge.ConectorIbge("ibge_sidra", cliente)
    raws = conector.fetch(datetime.now(UTC))
    assert [r.url.rsplit("/", 1)[1] for r in raws] == [
        "7060", "7060#aluguel", "4099", "5436", "5436#renda_homens", "5436#renda_mulheres",
    ]  # fmt: skip
    assert all(" " not in p for p in cliente.pedidos)
    assert "c315/7448" in cliente.pedidos[1] and cliente.pedidos[5].endswith("c2/5/h/n")
    assert conector.parse(raws[2])[0].titulo == "Desemprego"


def test_numeros_de_cada_lugar():
    linhas = [
        {
            "url": "https://x.example/4099",
            "payload": {"indicador": "desemprego", **ibge.ler_tabela(DESEMPREGO)},
        },
        {
            "url": "https://x.example/selic",
            "payload": {"indicador": "selic", "referencia": "2026-12-11", "valores": {"br": 13.75}},
        },
        {
            "url": "https://x.example/novo",
            "payload": {"indicador": "desconhecido", "valores": {"br": 1}},
        },
    ]
    numeros = exportar.preparar_numeros(linhas)
    assert [(n["indicador"], n["lugar"], n["valor"], n["brasil"]) for n in numeros] == [
        ("selic", "br", 13.75, None),
        ("desemprego", "bh", 4.2, 5.2),
        ("desemprego", "mg", 4.0, 5.2),
        ("desemprego", "br", 5.2, None),
    ]
    assert all(n["antes"] is None for n in numeros)


def test_ibge_traz_o_periodo_mais_antigo_para_comparar():
    antigo = [linha("6", "3106200", "6.1", "3º trimestre 2025", "202503")]
    meio = [linha("6", "3106200", "5.0", "2º trimestre 2026", "202602")]
    lido = ibge.ler_tabela(meio + DESEMPREGO + antigo)
    assert lido["valores"]["bh"] == 4.2
    assert lido["antes"] == {"referencia": "3º trimestre 2025", "valores": {"bh": 6.1}}
    numeros = exportar.preparar_numeros(
        [{"url": "https://x.example/4099", "payload": {"indicador": "desemprego", **lido}}]
    )
    # Minas e Brasil não vieram no período antigo: ficam sem comparação.
    assert [n["antes"] for n in numeros] == [
        {"valor": 6.1, "referencia": "3º trimestre 2025"}, None, None,
    ]  # fmt: skip


def test_banco_central_traz_o_valor_de_um_mes_antes():
    dolar = [
        {"data": "09/11/2026", "valor": "5.40"},
        {"data": "11/11/2026", "valor": "5.50"},
        {"data": "12/11/2026", "valor": "5.55"},
        {"data": "11/12/2026", "valor": "5.74"},
    ]
    assert bcb.ha_um_mes(dolar, HOJE) == {"referencia": "2026-11-11", "valores": {"br": 5.5}}
    assert bcb.ha_um_mes(dolar[2:], HOJE) is None
