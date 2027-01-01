import sqlite3
import struct

import pytest

from pipeline import empregos
from pipeline.territorios import DadosMudaram


def test_a_tabela_fica_com_o_horario_de_pico():
    csv = b"id_hex;peak;CMATT60\na;0;1\na;1;6e+05\nb;1;NA\n"
    lida = empregos.tabela(csv, "CMATT60")
    assert empregos.numero(lida["a"]["CMATT60"]) == 600_000
    assert empregos.numero(lida["b"]["CMATT60"]) == 0
    with pytest.raises(DadosMudaram):
        empregos.tabela(csv, "OUTRA")
    with pytest.raises(DadosMudaram):
        empregos.tabela(b"id_hex;peak\n")


def test_le_os_hexagonos_do_geopackage(tmp_path):
    anel = [(-43.9, -19.9), (-43.8, -19.9), (-43.8, -19.8), (-43.9, -19.9)]
    wkb = struct.pack("<BIII", 1, 3, 1, len(anel)) + b"".join(struct.pack("<2d", *p) for p in anel)
    cabeca = b"GP\x00\x03" + struct.pack("<i4d", 4326, 0, 0, 0, 0)
    banco = sqlite3.connect(tmp_path / "g.gpkg")
    banco.execute("create table gpkg_contents (table_name text)")
    banco.execute("insert into gpkg_contents values ('grade')")
    banco.execute("create table grade (geom blob, id_hex text)")
    banco.execute("insert into grade values (?, 'a')", (cabeca + wkb,))
    banco.commit()
    banco.close()
    lido = empregos.contornos((tmp_path / "g.gpkg").read_bytes())
    assert len(lido["a"]) == 3  # a última ponta repete a primeira
    x, y = lido["a"][0]
    assert 600_000 < x < 620_000 and 7_790_000 < y < 7_810_000  # BH, em metros


def quadrado(nome, x0, x1):
    """Um bairro de x0 a x1 (em metros), com 100 m de altura."""
    anel = [[x0, 0], [x1, 0], [x1, 100], [x0, 100], [x0, 0]]
    return {
        "properties": {"NOME": nome},
        "geometry": {"type": "MultiPolygon", "coordinates": [[anel]]},
    }


def test_cada_hexagono_tem_um_bairro_e_bairro_pequeno_usa_o_vizinho():
    meios = {"a": (50, 50), "b": (150, 50), "c": (305, 50)}
    bairros = [
        quadrado("Grande", 0, 200),
        quadrado("Vila", 210, 220),
        quadrado("Longe", 5000, 5100),
        quadrado("Beira", 310, 311),
    ]
    por_bairro, por_hex = empregos.nos_bairros(meios, bairros)
    assert por_bairro == {"Grande": ["a", "b"], "Vila": ["b"], "Beira": ["c"]}
    assert por_hex == {"a": "Grande", "b": "Grande", "c": "Beira"}


def test_metade_dos_empregos_comeca_pelos_maiores():
    assert empregos.metade({"a": 10, "b": 60, "c": 25, "d": 5}) == ["b"]
    assert empregos.metade({"a": 30, "b": 30, "c": 20, "d": 20}) == ["a", "b"]


def test_o_miolo_e_o_pedaco_continuo_com_mais_empregos():
    def lado(x):
        return [(x, 0), (x + 10, 0), (x + 10, 10), (x, 10)]

    aneis = {"a": lado(0), "b": lado(10), "ilha": lado(100)}
    lista, area = empregos.miolo(["ilha", "a", "b"], aneis, {"a": 6, "b": 5, "ilha": 9})
    assert lista == ["a", "b"]
    assert 200 < area.area < 280


def cidade(**mudar):
    """Dez hexágonos em fila, um por faixa de renda; o último é o mais rico e tem os empregos."""
    aneis, gente, uso, acesso = {}, {}, {}, {m: {} for m in empregos.MEIOS}
    for i in range(10):
        h, x = f"h{i}", 100 * i
        aneis[h] = [
            (x + a, 50 + b)
            for a, b in ((50, 0), (25, 43), (-25, 43), (-50, 0), (-25, -43), (25, -43))
        ]
        gente[h] = {"P001": "100" if i else "300", "R003": str(i + 1)}
        uso[h] = {"T001": "1000" if i == 9 else "0"}
        for m in acesso:
            acesso[m][h] = {"CMATT60": "1000" if m == "carro" else str(100 * i)}
    gente["vazio"] = {"P001": "0", "R003": "NA"}
    aneis["vazio"] = [(x + 100, y) for x, y in aneis["h9"]]
    uso["vazio"] = {"T001": "0"}
    if mudar.get("sem_renda"):
        gente["h0"]["R003"] = "NA"
    if mudar.get("demais"):
        acesso["publico"]["h5"]["CMATT60"] = "2000"
    territorio = [quadrado("t", -50, 1050)]
    return empregos.montar(
        aneis, gente, uso, acesso, territorio, [quadrado("A", -50, 150), quadrado("B", 150, 950)]
    )


def test_a_media_pesa_quem_mora():
    d = cidade()
    assert d["total"] == 1000 and d["moradores"] == 1200
    assert d["meios"][0] == "publico"
    a = next(b for b in d["bairros"] if b["nome"] == "A")
    assert a["parte"] == [2.5, 2.5, 2.5, 100]  # 300 pessoas com 0% e 100 com 10%
    assert [x[0] for x in d["decis"]] == [0, 10, 20, 30, 40, 50, 60, 70, 80, 90]
    assert d["longe"] == 25  # as 300 do primeiro hexágono, em 1.200
    assert len(d["lugares"]) == 10  # onde ninguém mora não entra
    assert d["miolo"]["empregos"] == 100 and d["miolo"]["da_cidade"] == 9.1
    assert d["miolo"]["d"].startswith("M")


def test_dado_estranho_para_a_conta():
    with pytest.raises(DadosMudaram):
        cidade(sem_renda=True)
    with pytest.raises(DadosMudaram):
        cidade(demais=True)
