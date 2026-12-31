from pipeline import parlamentos
from pipeline.composicao import Partidos


def pessoa(id, nome, partido, genero="feminino", uf="MG"):
    return {
        "id": id,
        "nome": nome,
        "partido": partido,
        "uf": uf,
        "genero": genero,
        "foto": f"https://exemplo.leg.br/{id}.jpg",
        "url": f"https://exemplo.leg.br/{id}",
        "condicao": None,
        "desde": None,
        "bloco": None,
        "liderancas": [],
    }


def membro(id, nome, partido, cargo=None, suplente=False):
    return {"id": id, "nome": nome, "partido": partido, "cargo": cargo, "suplente": suplente}


ALMG = {
    "casa": "almg",
    "lido_em": "2026-12-30",
    "parlamentares": [
        pessoa("1", "Beatriz Cerqueira", "PT"),
        pessoa("2", "Caporezzo", "PL", "masculino"),
        pessoa("3", "Fulano Sem Partido", "S/Partido", "masculino"),
        pessoa("4", "Ciclana", "MISSÃO"),
    ],
    "comissoes": [
        {
            "id": "1",
            "sigla": None,
            "nome": "Comissão de Administração Pública",
            "tipo": "permanente",
            "url": "https://www.almg.gov.br/c/1",
            "membros": [
                membro("2", "Caporezzo", "PL", suplente=True),
                membro("1", "Beatriz Cerqueira", "PT"),
                membro("4", "Ciclana", "MISSÃO", cargo="Presidente"),
            ],
        },
        {
            "id": "2",
            "sigla": None,
            "nome": "Comissão Extraordinária de Proteção dos Animais",
            "tipo": "extraordinaria",
            "url": "https://www.almg.gov.br/c/2",
            "membros": [membro("1", "Beatriz Cerqueira", "PT", cargo="Vice-Presidente")],
        },
        {
            "id": "3",
            "sigla": "CPI",
            "nome": "CPI ainda não instalada",
            "tipo": "cpi",
            "url": "https://www.almg.gov.br/c/3",
            "membros": [],
        },
    ],
}

PODE = {
    **ALMG,
    "casa": "senado",
    "parlamentares": [pessoa("9", "Fulana de Tal", "PODE", uf="SP")],
    "comissoes": [
        {
            **ALMG["comissoes"][0],
            "membros": [
                # Na comissão, a sigla cortada (como a Câmara faz); vale a da lista.
                membro("9", "Fulana de Tal", "REPUBLIC"),
                # Quem não está na lista (licenciado) fica com a sigla da comissão.
                membro("8", "Licenciado", "REPUBLIC"),
            ],
        }
    ],
}


def projeto(fonte, url, *autores, sigla="PL"):
    return {
        "fonte": fonte,
        "url": url,
        "payload": {"sigla": sigla, "autores": [{"nome": a} for a in autores]},
    }


LEIS = [
    projeto("almg", "u1", "Deputada Beatriz Cerqueira", "Deputado Caporezzo"),
    projeto("almg", "u1", "Deputada Beatriz Cerqueira"),  # outra versão do mesmo projeto
    projeto("almg", "u2", "Deputada Beatriz Cerqueira"),
    projeto("almg", "u3", "Deputada Beatriz Cerqueira", sigla="LEI"),  # lei não é projeto
    projeto("camara_deputados", "u4", "Beatriz Cerqueira"),  # outra casa
]


def montar():
    linhas = {
        "almg_composicao": [{"url": "https://almg/lista", "payload": ALMG}],
        "senado_composicao": [{"url": "https://senado/lista", "payload": PODE}],
    }
    return parlamentos.preparar(linhas, LEIS, Partidos.carregar())


def test_a_casa_com_os_quoruns():
    almg = montar()["almg"]
    assert (almg["nome"], almg["lugar"], almg["cadeiras"]) == ("Assembleia de Minas", "mg", 77)
    assert (almg["maioria"], almg["tres_quintos"]) == (39, 47)
    assert almg["membro"] == ["deputado estadual", "deputados estaduais"]
    assert almg["url"] == "https://almg/lista"
    assert parlamentos.maioria(513) == 257 and parlamentos.tres_quintos(513) == 308
    assert parlamentos.maioria(81) == 41 and parlamentos.tres_quintos(81) == 49


def test_partido_na_sigla_do_site():
    casas = montar()
    almg = {p["nome"]: p for p in casas["almg"]["membros"]}
    assert almg["Beatriz Cerqueira"]["partido"] == "PT"
    assert almg["Fulano Sem Partido"]["partido"] is None
    # O Missão não está em docs/partidos.yaml: fica com a grafia do site (cinza, mas no campo).
    assert almg["Ciclana"]["partido"] == "Missão"
    # "PODE" é o Podemos.
    assert casas["senado"]["membros"][0]["partido"] == "Podemos"
    fulana, licenciado = casas["senado"]["comissoes"][0]["membros"]
    assert (fulana["partido"], licenciado["partido"]) == ("Podemos", "Republicanos")


def test_id_unico_entre_casas_e_credito_da_foto():
    casas = montar()
    beatriz = casas["almg"]["membros"][0]
    assert beatriz["id"] == "almg-1"
    assert beatriz["credito"] == "Assembleia Legislativa de Minas Gerais"
    assert casas["senado"]["membros"][0]["id"] == "senado-9"


def test_comissoes_de_cada_um_e_presidente_primeiro():
    almg = montar()["almg"]
    adm, animais = almg["comissoes"]  # a CPI sem membros fica de fora
    assert adm["curto"] == "Administração Pública"
    assert animais["curto"] == "Proteção dos Animais"
    assert [m["nome"] for m in adm["membros"]] == ["Ciclana", "Beatriz Cerqueira", "Caporezzo"]
    assert adm["membros"][0]["presidente"] is True
    beatriz = next(p for p in almg["membros"] if p["nome"] == "Beatriz Cerqueira")
    assert [(c["nome"], c["tipo"], c["cargo"]) for c in beatriz["comissoes"]] == [
        ("Administração Pública", "permanente", None),
        ("Proteção dos Animais", "extraordinaria", "Vice-Presidente"),
    ]


def test_presidenta_tambem_preside():
    payload = {
        **ALMG,
        "comissoes": [
            {
                "id": "9",
                "sigla": None,
                "nome": "Comissão de Direitos Humanos",
                "tipo": "permanente",
                "url": "https://www.almg.gov.br/c/9",
                "membros": [
                    membro("5", "Bella Gonçalves", "PSOL", cargo="Presidenta"),
                    membro("6", "Fulana", "PT", cargo="Vice-Presidenta"),
                ],
            }
        ],
    }
    linhas = {"almg_composicao": [{"url": "https://almg/lista", "payload": payload}]}
    [dh] = parlamentos.preparar(linhas, LEIS, Partidos.carregar())["almg"]["comissoes"]
    assert [m["presidente"] for m in dh["membros"]] == [True, False]


def test_projetos_pelo_nome_sem_tratamento_e_so_da_casa():
    almg = {p["nome"]: p for p in montar()["almg"]["membros"]}
    assert almg["Beatriz Cerqueira"]["conta"] == {"projetos": 2}
    assert almg["Caporezzo"]["conta"] == {"projetos": 1}
    assert almg["Ciclana"]["conta"] == {"projetos": 0}


def test_casa_que_nao_foi_lida_fica_de_fora():
    assert set(montar()) == {"almg", "senado"}
    assert parlamentos.preparar({}, [], Partidos.carregar()) == {}


def test_nomes():
    assert parlamentos.de_quem("Deputada Beatriz Cerqueira") == "beatriz cerqueira"
    assert parlamentos.de_quem("Senador Renan Calheiros") == "renan calheiros"
    assert parlamentos.nome_curto("Comissão de Constituição e Justiça") == "Constituição e Justiça"
    assert (
        parlamentos.nome_curto("Comissão do Trabalho, da Previdência") == "Trabalho, da Previdência"
    )
    assert parlamentos.nome_curto("Comissão Parlamentar de Inquérito da Pedofilia") == "Pedofilia"
