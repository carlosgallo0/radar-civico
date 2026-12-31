import json
import math

import pytest

from pipeline import onibus
from pipeline.territorios import DadosMudaram

MAIOR = 0x88A881A4A5FFFFF


def pequeno(posicao, maior=MAIOR):
    """O pedaço 0 a 6 de um hexágono do nível 8."""
    n = (maior & ~(0xF << 52)) | (9 << 52)
    return f"{(n & ~(7 << 18)) | (posicao << 18):x}"


def grade(maiores=((0, 0),)):
    """Hexágonos inteiros: o pedaço do meio e os seis em volta, a 300 metros."""
    saida = {}
    for i, (x, y) in enumerate(maiores):
        maior = MAIOR + (i << 21)
        saida[pequeno(0, maior)] = (x, y)
        for p in range(1, 7):
            a = p * math.pi / 3
            saida[pequeno(p, maior)] = (x + 300 * math.cos(a), y + 300 * math.sin(a))
    return saida


def test_o_dia_vem_do_nome_do_arquivo_e_nao_do_titulo():
    dias = onibus.dias_uteis(
        [
            {"name": "Dicionário", "url": "https://x/dicionario.pdf"},
            {"name": "Matriz OD Quarta-feira dezembro 2026", "url": "https://x/od_20261202.csv"},
            {"name": "Matriz OD quarta-feira", "url": "https://x/od_20261212.csv"},  # é um sábado
            {"name": "od", "url": "https://x/od_20261104.csv"},
        ]
    )
    assert [d.isoformat() for d in dias] == ["2026-11-04", "2026-12-02"]
    with pytest.raises(DadosMudaram):
        onibus.dias_uteis([{"name": "x", "url": "https://x/matriz.csv"}])


def test_os_sete_pedacos_tem_o_mesmo_pai():
    assert {onibus.pai(pequeno(p)) for p in range(7)} == {f"{MAIOR:x}"}
    assert onibus.pai("89a881a4a57ffff") == "88a881a4a5fffff"
    with pytest.raises(DadosMudaram):
        onibus.pai(f"{MAIOR:x}")


def test_o_hexagono_maior_encaixa_nos_vizinhos():
    lado = 300 * math.sqrt(7)
    volta = [(lado * math.cos(a), lado * math.sin(a)) for a in (k * math.pi / 3 for k in range(6))]
    meios = grade(((0, 0), *volta))
    # Um da borda perdeu o pedaço do meio: a posição sai dos outros.
    del meios[pequeno(0, MAIOR + (1 << 21))]
    grandes, pontas = onibus.maiores(meios)
    assert grandes[f"{MAIOR + (1 << 21):x}"] == pytest.approx(volta[0], abs=0.01)
    assert len(pontas) == 6
    assert [math.hypot(*p) for p in pontas] == pytest.approx([lado / math.sqrt(3)] * 6)


def contas(viagens, territorios=("VN1", "HC1")):
    meios = grade(((0, 0), (8000, 0)))
    onde = {h: territorios[0] if x < 4000 else territorios[1] for h, (x, _) in meios.items()}
    return onibus.somar(viagens, meios, onde)


CASA, CENTRO = pequeno(0), pequeno(0, MAIOR + (1 << 21))


def test_de_manha_a_borda_perde_e_o_centro_ganha():
    d = contas([(6, CASA, CENTRO)] * 60 + [(18, CENTRO, CASA)] * 50)
    casa, centro = d["saldo"][onibus.pai(CASA)], d["saldo"][onibus.pai(CENTRO)]
    assert (casa[2], casa[3], casa[14], casa[-1]) == (0, -60, -60, -10)
    assert centro == d["miolo"] == [-v for v in casa]
    assert d["por_hora"][3] == 60 and sum(d["por_hora"]) == 110


def test_so_a_manha_diz_para_onde_a_regiao_vai():
    d = contas([(6, CASA, CENTRO)] * 60 + [(18, CENTRO, CASA)] * 50)
    assert [(r["nome"], r["viagens"], r["km"]) for r in d["regioes"]] == [("Venda Nova", 60, 8.0)]
    assert d["regioes"][0]["vao"] == {"Centro-Sul": 60}
    assert d["regioes"][0]["caminhos"] == {onibus.pai(CENTRO): 60}


def test_lugar_com_pouca_gente_nao_aparece():
    d = contas([(6, CASA, CENTRO)] * 9)
    assert d["saldo"] == {}
    assert d["regioes"][0]["caminhos"] == {}


def test_viagem_para_fora_da_grade_conta_no_total_e_so():
    d = contas([(6, CASA, CENTRO)] * 60 + [(6, CASA, "89a88cffffffff0")] * 3)
    assert (d["viagens"], d["fora_da_grade"]) == (63, 3)
    assert d["regioes"][0]["viagens"] == 60
    with pytest.raises(DadosMudaram):
        contas([(6, CASA, "89a88cffffffff0")] * 3)


class Cliente:
    def __init__(self, paginas):
        self.paginas, self.pedidos = list(paginas), []

    def obter(self, url, maximo=0):
        self.pedidos.append(url)
        return json.dumps({"result": {"records": self.paginas.pop(0), "total": 3}}).encode()


def test_baixar_junta_as_paginas_e_nunca_pede_o_codigo_do_cartao():
    cliente = Cliente([f"6,{CASA},{CENTRO}\n18,{CENTRO},{CASA}\n", f"7,{CASA},{CENTRO}\n"])
    assert [v[0] for v in onibus.baixar(cliente, "r")] == [6, 18, 7]
    assert "offset=2" in cliente.pedidos[1]
    assert not any("ID_USUARIO" in p for p in cliente.pedidos)


def test_matriz_pela_metade_para():
    with pytest.raises(DadosMudaram):
        list(onibus.baixar(Cliente([f"6,{CASA},{CENTRO}\n", ""]), "r"))
