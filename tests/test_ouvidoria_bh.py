import json
from datetime import UTC, datetime
from urllib.parse import parse_qs, urlsplit

import pytest

from connectors import ouvidoria_bh as ouv
from connectors.indicadores_bh import PortalMudou
from pipeline import painel

AGORA = datetime.now(UTC)


def linha(n, mes, servico="Tapa-Buraco", regional="BARREIRO"):
    return {ouv.PROTOCOLO: n, ouv.DATA: f"05/{mes}", "Servico": servico, "Regional": regional}


def recurso(nome, ativo=True):
    return {"name": nome, "id": nome[:12], "datastore_active": ativo}


ARQUIVOS = [
    recurso("2024.jan-dez.dados.abertos.csv"),
    recurso("2025.jan.dados.abertos.csv"),
    recurso("2025.jan-dez. dados.abertos.csv"),
    recurso("2026.jan-jan.dados.abertos.csv"),
    recurso("2026.jan-fev.dados.abertos.csv"),
    recurso("2026.jan-mar.dados.abertos.csv", ativo=False),
]
# 2025 inteiro, com 10 por mês; em 2026, dois meses.
ANTES = [linha(f"{m}-{i}/25", f"{m:02}/2025") for m in range(1, 13) for i in range(10)]
AGORA_LINHAS = [
    *[linha(f"a{i}", "01/2026", "Cirurgia", "HIPERCENTRO") for i in range(12)],
    *[linha(f"b{i}", "02/2026", "CIRURGIA", "CENTRO-SUL") for i in range(9)],
    *[linha(f"c{i}", "02/2026", "Coleta de Lixo Domiciliar - Reclamação", None) for i in range(4)],
    # A mesma reclamação, em outra etapa.
    linha("a0", "01/2026", "Cirurgia", "HIPERCENTRO"),
]


class Cliente:
    def __init__(self, arquivos=ARQUIVOS, some=0):
        self.arquivos, self.some, self.pedidos = arquivos, some, []

    def obter(self, url):
        campos = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        self.pedidos.append(campos)
        if "package_show" in url:
            resultado = {"resources": self.arquivos}
        else:
            todas = {"2025.jan-dez": ANTES, "2026.jan-fev": AGORA_LINHAS}[campos["resource_id"]]
            de = int(campos["offset"])
            vieram = todas[de : de + int(campos["limit"])]
            resultado = {"total": len(todas) + self.some, "records": vieram}
        return json.dumps({"success": True, "result": resultado}).encode()


def ler(cliente):
    [raw] = ouv.ConectorOuvidoriaBH("ouvidoria_bh", cliente).fetch(AGORA)
    return raw


def test_conta_os_ultimos_doze_meses(monkeypatch):
    monkeypatch.setattr(ouv, "POR_VEZ", 50)  # obriga a pedir em partes
    dado = ler(Cliente()).payload
    assert (dado["de"], dado["ate"], len(dado["meses"])) == ("2025-03", "2026-02", 14)
    # 10 meses de 2025 e 25 de 2026: a repetida entra uma vez só.
    assert dado["total"] == 100 + 25
    assert dado["temas"]["consultas"]["total"] == 21
    assert dado["temas"]["consultas"]["meses"][-3:] == [0, 12, 9]
    # Os meses vão até o começo do ano anterior; o placar, não.
    assert dado["temas"]["ruas"]["meses"][:2] == [10, 10]
    assert dado["temas"]["ruas"]["total"] == 100


def test_servico_escrito_de_dois_jeitos_e_um_so():
    temas = ler(Cliente()).payload["temas"]
    assert temas["consultas"]["servicos"] == [{"nome": "Cirurgia", "total": 21}]
    # Serviço com poucas reclamações não é citado.
    assert temas["lixo"]["servicos"] == []


def test_por_regional():
    dado = ler(Cliente()).payload
    assert dado["sem_regional"] == 4
    # O Hipercentro fica dentro da Centro-Sul.
    assert dado["regionais"]["Centro-Sul"] == {"total": 21, "temas": {"consultas": 21}}
    assert set(dado["regionais"]) == {"Barreiro", "Centro-Sul"}


def test_contagem_pequena_numa_regional_nao_sai():
    linhas = [*ANTES, linha("x", "01/2026", "Cirurgia", "NORTE")]
    norte = ouv.contar(linhas)["regionais"]["Norte"]
    assert norte == {"total": 1, "temas": {"consultas": None}}


def test_so_pede_o_que_conta():
    """LGPD: nem gênero, nem remédio, nem especialidade; e o protocolo não é guardado."""
    cliente = Cliente()
    raw = ler(cliente)
    lidos = [p for p in cliente.pedidos if "resource_id" in p]
    assert {p["resource_id"] for p in lidos} == {"2025.jan-dez", "2026.jan-fev"}
    assert {p["fields"] for p in lidos} == {",".join(ouv.CAMPOS)}
    assert {json.loads(p["filters"])["Tipologia"] for p in lidos} == {"Reclamação"}
    assert "a0" not in json.dumps(raw.payload)
    [item] = ouv.ConectorOuvidoriaBH("ouvidoria_bh", cliente).parse(raw)
    assert item.tipo == "indicador"


@pytest.mark.parametrize(
    ("servico", "tema"),
    [
        # Mudou de nome em abril de 2026: as duas no mesmo tema.
        ("Consulta Médica de Saúde da Família e Comunidade - ESF", "consultas"),
        ("Consulta Especializada", "consultas"),
        ("Normas e Procedimentos das Unidades de Saúde", "posto"),
        ("Cadastro de Usuários de Saúde", "posto"),
        ("Renovação de Receita", "remedios"),
        ("Fale com a Receita Municipal - Orientação", "impostos"),
        ("Deposição Irregular de Lixo, Entulho ou Poda de Árvore - Fiscalização", "lixo"),
        ("Árvore ? Poda de Árvore em Passeios, Praças, Etc", "arvores"),
        ("Denúncia Sobre Condições Sanitárias de Estabelecimentos (Farmácias)", "irregular"),
        ("Denúncia Sobre Condições de Higiene e Limpeza na Criação de Animais", "animais"),
        ("Concessão de Progressão por Escolaridade", "servidor"),
        ("Administração Escolar", "escolas"),
        ("Cartão BHBUS Benefício Inclusão", "onibus"),
        ("Fiscalização de veículos estacionados em locais proibidos", "transito"),
        ("Não é competência da PBH", "outros"),
        (None, "outros"),
    ],
)
def test_tema(servico, tema):
    assert ouv.tema_de(servico) == tema


def test_nome_do_servico_legivel():
    assert ouv._legivel("MAUS TRATOS DE ANIMAIS") == "Maus tratos de animais"
    assert ouv._legivel("Árvore ? Poda em Praças") == "Árvore: Poda em Praças"


@pytest.mark.parametrize(
    ("cliente", "erro"),
    [
        (Cliente(some=1), "linhas"),
        (Cliente(arquivos=ARQUIVOS[:1] + ARQUIVOS[3:]), "dezembro"),
        (Cliente(arquivos=[]), "Nenhum"),
    ],
)
def test_arquivo_que_falta_ou_vem_pela_metade_avisa(cliente, erro):
    with pytest.raises(PortalMudou, match=erro):
        ler(cliente)


def test_servicos_ou_datas_que_mudaram_avisam():
    with pytest.raises(PortalMudou, match="serviços"):
        ouv.contar([x | {"Servico": "Código 12"} for x in ANTES] + [linha("z", "01/2026")])
    with pytest.raises(PortalMudou, match="datas"):
        ouv.contar([x | {ouv.DATA: "2025-01-05"} for x in ANTES])


def test_vai_para_o_painel():
    raw = ler(Cliente())
    pronto = painel.preparar([{"payload": raw.payload, "url": raw.url}])["reclamacoes"]
    assert pronto["total"] == 125 and pronto["url"] == raw.url and "indicador" not in pronto
