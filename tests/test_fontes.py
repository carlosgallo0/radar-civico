from pipeline import fontes


def test_catalogo_valido():
    catalogo = fontes.carregar()
    ids = [f.id for f in catalogo]
    assert len(ids) == len(set(ids))
    assert {f.id for f in fontes.ativas(catalogo)} == {
        "estado_de_minas", "diario_do_comercio", "o_fator",
        "brasil_de_fato_mg", "agencia_brasil", "agencia_minas", "almg", "cmbh_noticias",
        "agenda_bh", "eventos_licenciados", "centros_culturais",
        "cineart", "palacio_artes", "belas_artes", "cinema_minas",
        "cine_santa_tereza", "clube_de_jazz", "cafe_com_letras", "teatro_feluma", "ccbb_bh",
        "espaco_do_conhecimento", "culturaliza",
        "cmbh", "camara_deputados", "senado",
        "brazil_journal", "metro_quadrado", "pbh_obras", "pbh_noticias", "pbh_temas", "nobel",
        "inmet", "trata_brasil", "abes", "manuelzao", "cbh_velhas",
        "siconfi", "o_tempo", "nexo", "nexo_pp", "pbh_cultura",
        "bhaz", "almg_noticias", "fjp", "obs_mineracao", "reporter_brasil", "agencia_publica",
        "caos_planejado", "labcidade",
        "camara_noticias", "senado_noticias", "the_conversation", "ibge_noticias",
        "outras_palavras", "millenium", "rascunho", "arte_brasileiros", "scream_yell", "dw",
        "bcb_sgs", "ibge_sidra",
        "nytimes", "onu_news", "comissao_europeia", "casa_branca", "cgtn", "mercopress",
        "art_newspaper", "unesco_patrimonio",
        "emendas_pix",
        "emendas_mg",
        "gasto_bh",
        "cmbh_plenario",
        "cmbh_comissoes",
        "cmbh_vereadores",
        "almg_composicao",
        "camara_composicao",
        "camara_votacoes",
        "senado_votacoes",
        "senado_composicao",
        "dom_bh",
        "sejusp",
        "indicadores_bh",
        "rua_bh",
        "ouvidoria_bh",
        "inmet_historico", "ana_sar",
    }  # fmt: skip


def test_toda_fonte_ativa_tem_conector():
    for fonte in fontes.ativas(fontes.carregar()):
        assert fontes.criar_conector(fonte, cliente=None).name == fonte.id


def test_google_news_fica_desligado():
    [google] = [f for f in fontes.carregar() if f.id == "google_news_bh"]
    assert not google.ativo


def test_instancias_que_o_banco_aceita():
    aceitas = {"bairro", "bh", "rmbh", "mg", "br"}
    for fonte in fontes.carregar():
        assert set(fonte.instancia) <= aceitas, fonte.id
