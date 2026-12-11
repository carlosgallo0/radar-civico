import json
from datetime import UTC, date, datetime
from urllib.parse import parse_qs, urlsplit

import pytest

from connectors.emendas_pix import ConectorEmendasPix, TransferegovMudou, pagos
from pipeline import banco, emendas, exportar, fontes

BH = "18715383000140"


def plano(n, parlamentar="Fulana", nome="MUNICIPIO DE SAO JOAO DEL REI", uf="MG", **mais):
    return {
        "id_plano_acao": n,
        "situacao_plano_acao": "CIENTE",
        "codigo_parlamentar_emenda_plano_acao": parlamentar,
        "nome_parlamentar_emenda_plano_acao": parlamentar,
        "cnpj_beneficiario_plano_acao": "1",
        "nome_beneficiario_plano_acao": nome,
        "uf_beneficiario_plano_acao": uf,
        "codigo_descricao_areas_politicas_publicas_plano_acao": "15-Urbanismo / 451-Obras",
        "valor_custeio_plano_acao": None,
        "valor_investimento_plano_acao": 100.0,
        **mais,
    }


PLANOS = [
    plano(1),
    plano(2, "Beltrano", "MUNICIPIO DE BELO HORIZONTE", cnpj_beneficiario_plano_acao=BH),
    plano(3, situacao_plano_acao="IMPEDIDO"),
    plano(4, "Sicrana", "ESTADO DA BAHIA", "BA", valor_investimento_plano_acao=300.0),
]
TABELAS = {
    "plano_acao_especial": PLANOS,
    "empenho_especial": [{"id_empenho": 10, "id_plano_acao": 1}],
    "documento_habil_especial": [{"id_dh": 20, "id_empenho": 10, "valor_dh": 40.0}],
    "ordem_pagamento_ordem_bancaria_especial": [
        {"id_op_ob": 30, "id_dh": 20, "data_emissao_ob": "2026-07-01"}
    ],
}


class Cliente:
    def __init__(self, tabelas=TABELAS, ano=None):
        self.tabelas, self.ano, self.urls = tabelas, ano, []

    def obter(self, url):
        self.urls.append(url)
        partes = urlsplit(url)
        q = {k: v[0] for k, v in parse_qs(partes.query).items()}
        linhas = self.tabelas[partes.path.rsplit("/", 1)[-1]]
        if self.ano and q.get("ano_plano_acao") not in (None, f"eq.{self.ano}"):
            linhas = []
        inicio = int(q["offset"])
        return json.dumps(linhas[inicio : inicio + int(q["limit"])]).encode()


def ler(cliente=None, hoje=date(2026, 12, 10)):
    return ConectorEmendasPix("emendas_pix", cliente or Cliente())._ler(hoje)[1]


def test_junta_a_emenda_com_o_que_foi_pago():
    dados = ler()
    assert [(e["valor"], e["pago"], e["impedida"]) for e in dados["emendas"]] == [
        (100, 40, False), (100, 0, False), (100, 0, True), (300, 0, False),
    ]  # fmt: skip


def test_nao_pede_dados_bancarios():
    cliente = Cliente()
    ler(cliente)
    assert not [u for u in cliente.urls if "conta" in u or "agencia" in u or "banco_" in u]


def test_documento_sem_ordem_bancaria_nao_foi_pago():
    empenhos = [{"id_empenho": 1, "id_plano_acao": 9}]
    documentos = [{"id_dh": 1, "id_empenho": 1, "valor_dh": 5}]
    ordem = {"id_dh": 1, "data_emissao_ob": None}
    assert pagos(empenhos, documentos, [ordem]) == {}


def test_le_todas_as_paginas():
    muitos = [plano(n) for n in range(1500)]
    assert len(ler(Cliente({**TABELAS, "plano_acao_especial": muitos}))["emendas"]) == 1500


def test_em_janeiro_mostra_o_ano_anterior():
    assert ler(Cliente(ano=2026), date(2027, 1, 5))["ano"] == 2026


def test_nada_em_dois_anos_avisa():
    with pytest.raises(TransferegovMudou):
        ler(Cliente({**TABELAS, "plano_acao_especial": []}))


def test_recortes():
    prontas = emendas.preparar([{"payload": ler()}])
    assert {k: v["total"] for k, v in prontas.items()} == {"bh": 100, "mg": 200, "br": 500}
    assert prontas["mg"]["impedido"] == 100
    assert prontas["mg"]["pago"] == 40
    assert prontas["bh"]["destino"] == []
    assert [b["nome"] for b in prontas["br"]["destino"]] == ["Bahia", "Minas Gerais"]
    [fulana] = [b for b in prontas["br"]["quem"] if b["nome"] == "Fulana"]
    assert fulana["partes"] == [{"nome": "São João del Rei (MG)", "valor": 100}]


def test_homonimos_nao_se_misturam():
    planos = [plano(1), plano(2, codigo_parlamentar_emenda_plano_acao="outro")]
    prontas = emendas.preparar(
        [{"payload": ler(Cliente({**TABELAS, "plano_acao_especial": planos}))}]
    )
    assert [b["nome"] for b in prontas["mg"]["quem"]] == ["Fulana", "Fulana"]


def test_resto_diz_quantos_sao():
    planos = [plano(n, nome=f"MUNICIPIO DE CIDADE{n}") for n in range(6)]
    prontas = emendas.preparar(
        [{"payload": ler(Cliente({**TABELAS, "plano_acao_especial": planos}))}]
    )
    assert prontas["mg"]["quem"][0]["partes"][-1] == {"nome": "Outros 2", "valor": 200}


@pytest.mark.parametrize(
    ("texto", "nome"),
    [
        ("6-Segurança Pública / 181-Policiamento", "Segurança pública"),
        ("12-Educação / 361-Fundamental , 12-Educação / 362-Médio", "Educação"),
        ("12-Educação / 361-Fundamental , 10-Saúde / 301-Básica", "Mais de uma área"),
        (None, "Não informada"),
    ],
)
def test_area(texto, nome):
    assert emendas.area({"area": texto}) == nome


def test_nomes():
    assert emendas.beneficiario("MUNICIPIO DE DIVINOPOLIS", "MG") == "Divinópolis"
    assert emendas.beneficiario("ESTADO DE MINAS GERAIS", "MG") == "Governo de Minas Gerais"
    assert emendas.beneficiario("MUNICIPIO DE CAMPO DO MEIO", "MG") == "Campo do Meio"


def test_do_banco_ao_site(conn):
    fontes.sincronizar(conn, fontes.carregar())
    conector = ConectorEmendasPix("emendas_pix", Cliente())
    raws = conector.fetch(datetime.now(UTC))
    banco.gravar(conn, raws, [item for raw in raws for item in conector.parse(raw)])
    assert exportar.ler(conn)["emendas"].keys() == {"bh", "mg", "br"}
