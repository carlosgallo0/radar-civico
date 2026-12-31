import io
import re
import zipfile

import inflate64
import openpyxl
import pytest

from pipeline import escolas
from pipeline.escolas import Notas
from pipeline.territorios import DadosMudaram


class Cliente:
    """Devolve só a faixa pedida, como o servidor do Inep."""

    def __init__(self, conteudo):
        self.conteudo = conteudo

    def obter(self, url, cabecalhos=None, maximo=0):
        a, b = re.match(r"bytes=(\d*)-(\d+)", cabecalhos["Range"]).groups()
        return self.conteudo[int(a) : int(b) + 1] if a else self.conteudo[-int(b) :]


def zipar(arquivos, metodo=zipfile.ZIP_DEFLATED):
    saida = io.BytesIO()
    with zipfile.ZipFile(saida, "w", metodo) as z:
        for nome, texto in arquivos.items():
            z.writestr(nome, texto)
    return saida.getvalue()


@pytest.mark.parametrize("metodo", [zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED])
def test_le_um_arquivo_do_zip_por_pedacos(metodo, monkeypatch):
    monkeypatch.setattr(escolas, "PEDACO", 7)
    pacote = zipar({"d/ITENS.csv": "x", "d/RESULTADOS_2025.csv": "a;b\n1;2\n3;4"}, metodo)
    # O índice é lido inteiro; só os dados vêm aos pedaços.
    lidas = list(escolas.ZipRemoto(Cliente(pacote), "u").linhas("resultados_2025.csv"))
    assert lidas == [b"a;b", b"1;2", b"3;4"]
    with pytest.raises(DadosMudaram):
        list(escolas.ZipRemoto(Cliente(pacote), "u").linhas("PARTICIPANTES.csv"))


def test_abre_o_formato_que_o_python_nao_abre():
    d = inflate64.Deflater()
    assert escolas._abridor(9)(d.deflate(b"notas" * 50) + d.flush()) == b"notas" * 50
    with pytest.raises(DadosMudaram):
        escolas._abridor(99)


CABECALHO = (
    "CO_ESCOLA;CO_MUNICIPIO_ESC;TP_PRESENCA_CN;TP_PRESENCA_CH;TP_PRESENCA_LC;TP_PRESENCA_MT;"
    "NU_NOTA_CN;NU_NOTA_CH;NU_NOTA_LC;NU_NOTA_MT;NU_NOTA_REDACAO;CO_MUNICIPIO_PROVA"
)


def test_soma_so_quem_estuda_em_bh_e_fez_as_cinco_provas():
    linhas = [
        CABECALHO,
        "31000001;3106200;1;1;1;1;500;500;500;500;500;3106200\r",
        "31000001;3106200;1;1;1;1;600;600;600;600;700;3106200\r",
        "31000001;3106200;0;1;1;0;;500;500;;500;3106200",  # faltou num dos dias
        ";;1;1;1;1;900;900;900;900;900;3106200",  # fez a prova em BH, sem escola
        "31000009;3118601;1;1;1;1;900;900;900;900;900;3106200",  # estuda em Contagem
    ]
    notas = escolas.somar_notas(x.encode() for x in linhas)
    assert list(notas) == [31000001]
    n = notas[31000001]
    assert (n.alunos, n.por_prova()) == (2, [550, 550, 550, 550, 600])
    assert n.media_somada == 1120
    with pytest.raises(DadosMudaram):
        escolas.somar_notas([b"CO_ESCOLA;OUTRA"])


def test_a_planilha_acha_o_cabecalho_e_so_guarda_bh():
    livro = openpyxl.Workbook()
    folha = livro.active
    for linha in (
        ["Nível socioeconômico"],
        ["ID_ESCOLA", "CO_MUNICIPIO", "MEDIA"],
        [1, 3106200, 5.2],
        [2, 3106200, "ND"],
        [3, 3118601, 4.0],
    ):
        folha.append(linha)
    b = io.BytesIO()
    livro.save(b)
    lida = escolas.planilha(b.getvalue(), "ID_ESCOLA", "MEDIA")
    assert lida == {1: 5.2, 2: "ND"}
    assert escolas.numeros(lida) == {1: 5.2}
    assert escolas.planilha(zipar({"x.xlsx": b.getvalue()}), "ID_ESCOLA", "MEDIA") == lida
    with pytest.raises(DadosMudaram):
        escolas.planilha(b.getvalue(), "ID_ESCOLA", "OUTRA")


def test_o_censo_da_nome_rede_e_terceiro_ano():
    linhas = [
        b"CO_MUNICIPIO;CO_ENTIDADE;NO_ENTIDADE;TP_DEPENDENCIA;QT_MAT_MED_3",
        b'3106200;31000001;"EE X";2;40',
        b"3118601;3106200;OUTRA;2;40",
    ]
    assert escolas.matriculas(linhas) == {31000001: {"nome": "EE X", "rede": "2", "terceiro": 40}}


def notas(media, alunos=100):
    n = Notas()
    for i in range(alunos):
        n.juntar([media + (20 if i % 2 else -20)] * 5)
    return n


def cidade(extra=None, saeb_extra=300, **mudar):
    """Vinte estaduais em cima da reta e uma candidata a surpreender, a de código 99."""
    renda = {i: 5 + i / 20 for i in range(20)} | {99: 5.5}
    medias = {i: 500 + 5 * i + (2 if i % 2 else -2) for i in range(20)} | {99: 600}
    enem = [{e: notas(m) for e, m in medias.items()} for _ in range(2)]
    for ano, nota in (extra or {}).items():
        enem[ano][99] = nota
    censo = {e: {"nome": f"EE ESCOLA {e}", "rede": "2", "terceiro": 120} for e in renda}
    censo[99] |= mudar
    # As particulares precisam existir para a outra reta.
    particulares = {200 + i: 60 + i for i in range(5)}
    for e, r in particulares.items():
        censo[e] = {"nome": f"COLEGIO {e}", "rede": "4", "terceiro": 110}
        for ano in enem:
            ano[e] = notas(600 + 3 * (r - 60))
    saeb = {i: 4 + i / 20 for i in range(20)} | {99: saeb_extra}
    return escolas.montar(enem, censo, {"publica": renda, "particular": particulares}, saeb)


def surpreendem(d):
    return [e["id"] for e in d["escolas"] if e.get("surpreende")]


def test_surpreende_quem_passa_do_esperado_nos_dois_anos_e_no_saeb():
    d = cidade()
    assert surpreendem(d) == [99]
    achada = next(e for e in d["escolas"] if e["id"] == 99)
    assert achada["diferenca"] > 40 and achada["alunos"] == 200
    assert d["grupos"]["publica"]["escolas"] == 21


def test_um_ano_bom_so_nao_basta():
    assert surpreendem(cidade({0: notas(540)})) == []


def test_ir_mal_no_saeb_tira_o_destaque():
    assert surpreendem(cidade(saeb_extra=1)) == []


def test_pouca_gente_na_prova_fica_de_fora():
    assert cidade(terceiro=1000)["fora"]["poucos_na_prova"] == 1
    assert cidade({1: notas(600, 19)})["fora"]["poucos_alunos"] == 1
    assert 99 not in [e["id"] for e in cidade(terceiro=0)["escolas"]]


def test_federal_e_militar_aparecem_sem_nota_esperada():
    d = cidade(nome="COLEGIO TIRADENTES PMMG GAMELEIRA")
    tiradentes = next(e for e in d["escolas"] if e["id"] == 99)
    assert tiradentes["grupo"] == "especial" and "diferenca" not in tiradentes
    assert escolas.grupo("UFMG - COLEGIO TECNICO", "1") == "especial"
    assert d["grupos"]["publica"]["escolas"] == 20


def test_nome_da_escola():
    nome = escolas.nome_da_escola
    assert nome("EE MARIA LUIZA MIRANDA BASTOS") == "E.E. Maria Luiza Miranda Bastos"
    assert nome("COL CHROMOS VENDA NOVA") == "Colégio Chromos Venda Nova"
    assert nome("COLEGIO ARNALDO - UNIDADE FUNCIONARIOS") == "Colégio Arnaldo, Funcionários"
    assert nome("COLEGIO DONA CLARA - UNIDADE 2") == "Colégio Dona Clara, Unidade 2"
    assert nome("EE SAGRADA FAMILIA II") == "E.E. Sagrada Família II"
    assert nome("UFMG - COLEGIO TECNICO") == "Coltec, da UFMG"
