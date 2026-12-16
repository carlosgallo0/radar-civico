from datetime import UTC, datetime, timedelta

from pipeline import em_alta

AGORA = datetime(2026, 12, 12, 15, tzinfo=UTC)


def noticia(
    titulo, linha_fina=None, horas=1, lugar="bh", eixo="economia", tema="transporte", epicos=()
):
    return {
        "epicos": [{"epico": e, "subtemas": {}} for e in epicos],
        "titulo": titulo,
        "linha_fina": linha_fina,
        "data": (AGORA - timedelta(hours=horas)).isoformat(),
        "lugar": lugar,
        "eixo": eixo,
        "tema": tema,
    }


def termos(noticias, janela="7d", lugar="bh"):
    return {t["termo"]: t["n"] for t in em_alta.em_alta(noticias, AGORA)[janela][lugar]["termos"]}


def test_expressao_toma_o_lugar_da_palavra_que_so_aparece_nela():
    noticias = [
        noticia("Greve de ônibus começa na segunda em BH"),
        noticia("Prefeitura negocia o fim da greve de ônibus"),
        noticia("Greve de ônibus: veja o que funciona"),
        noticia("Ônibus novos chegam à Pampulha"),
        noticia("Tarifa de ônibus sobe em janeiro"),
        noticia("Ônibus elétrico na Savassi"),
        noticia("Linha de ônibus muda de rota"),
    ]
    achados = termos(noticias)
    assert achados["ônibus"] == 7
    assert achados["greve de ônibus"] == 3
    assert "greve" not in achados


def test_nome_proprio_com_maiuscula_e_sobrenome_que_nada_acrescenta():
    noticias = [
        noticia("Lula da Silva sanciona lei do ajuste fiscal", lugar="br"),
        noticia("Governo Lula envia pacote ao Congresso", lugar="br"),
        noticia("Oposição critica Lula", lugar="br"),
    ]
    achados = termos(noticias, lugar="br")
    assert achados["Lula"] == 3
    assert not any("Silva" in t for t in achados)


def test_titulo_e_linha_fina_contam_uma_vez_por_noticia():
    noticias = [
        noticia("Metrô para amanhã", "O metrô de BH para por causa da greve. O metrô volta sexta."),
        noticia("Metrô tem nova estação", None),
    ]
    [metro] = em_alta.em_alta(noticias, AGORA)["7d"]["bh"]["termos"]
    assert (metro["termo"], metro["n"], metro["titulo"]) == ("metrô", 2, 2)


def test_so_na_linha_fina_nao_basta():
    noticias = [noticia("Tarifa sobe", "Reajuste da Copasa"), noticia("Conta sobe", "Copasa")]
    assert "Copasa" not in termos(noticias)


def test_palavras_vazias_genericas_e_numeros_ficam_de_fora():
    noticias = [noticia("Governo anuncia nesta sexta-feira (11) 2026 obras")] * 3
    assert set(termos(noticias)) == {"obras"}


def test_plural_conta_com_o_singular():
    noticias = [noticia("Obra na Savassi"), noticia("Obras no Barreiro"), noticia("Obras atrasam")]
    assert termos(noticias)["obras"] == 3


def test_crimes_e_famosos_ficam_de_fora():
    noticias = [noticia("Fulano de Tal é preso", tema="ocorrencias")] * 3
    assert termos(noticias) == {}


def test_janelas_lugares_eixos_e_mapa_de_calor():
    noticias = [
        noticia("Chuva forte em BH", horas=2, eixo="economia"),
        noticia("Chuva derruba árvores", horas=30, eixo="economia"),
        noticia("Chuva adia show", horas=50, eixo="cultura"),
        noticia("Chuva em Minas", horas=2, lugar="mg"),
    ]
    resultado = em_alta.em_alta(noticias, AGORA)
    assert resultado["24h"]["bh"]["termos"] == []  # uma notícia só não faz assunto
    [chuva] = resultado["7d"]["bh"]["termos"]
    assert chuva["n"] == 3
    assert chuva["eixos"] == [0, 2, 1]
    assert chuva["calor"] == [0, 0, 0, 0, 1, 1, 1]
    assert resultado["7d"]["bh"]["total"] == 3
    # Sem notícias guardadas da semana anterior inteira, não há comparação.
    assert chuva["antes"] is None


def test_compara_com_a_janela_anterior():
    noticias = [noticia("Chuva em BH", horas=h) for h in (1, 2, 3, 30, 200)]
    noticias.append(noticia("Calor em BH", horas=400))
    [chuva] = em_alta.em_alta(noticias, AGORA)["7d"]["bh"]["termos"]
    assert (chuva["n"], chuva["antes"]) == (4, 1)


def test_sem_noticias():
    resultado = em_alta.em_alta([], AGORA)
    assert resultado["24h"]["mundo"] == {"total": 0, "termos": [], "epicos": {}}


def test_cada_assunto_diz_em_que_noticias_foi_contado():
    noticias = [
        noticia("Greve de ônibus em BH", horas=2),
        noticia("Assaltante preso no ônibus", tema="ocorrencias", horas=3),
        noticia("Motoristas mantêm greve de ônibus", horas=5),
        noticia("Greve de ônibus em Contagem", lugar="mg", horas=5),
        # Fora da janela de 24 horas, mas é do mesmo assunto: o site decide o período.
        noticia("Greve de ônibus chega ao terceiro dia", horas=60),
    ]
    [greve] = em_alta.em_alta(noticias, AGORA)["24h"]["bh"]["termos"]
    assert greve["termo"] == "greve de ônibus"
    assert greve["n"] == 2
    assert greve["noticias"] == [0, 2, 4]


def test_nome_proprio_pesa_mais_na_disputa_pela_ultima_vaga():
    docs = {("bairro",): {1, 2, 3, 4}, ("sanches",): {5, 6, 7}}
    titulos = dict(docs)
    assert em_alta.escolher(docs, titulos, quantos=1) == [("bairro",)]
    assert em_alta.escolher(docs, titulos, {"sanches"}, quantos=1) == [("sanches",)]


def test_a_lista_sai_na_ordem_das_contagens():
    docs = {("bairro",): {1, 2, 3, 4}, ("sanches",): {5, 6, 7}}
    assert em_alta.escolher(docs, dict(docs), {"sanches"}) == [("bairro",), ("sanches",)]


def test_na_semana_cada_faixa_tem_os_seus_assuntos():
    # Na lista geral, "ônibus" toma a frente; contado só na Cultura, "Teatro" aparece.
    noticias = [noticia(f"Ônibus muda {i}", horas=i + 1) for i in range(5)]
    noticias += [
        noticia("Teatro Marília reabre", eixo="cultura", tema="cultura", horas=2),
        noticia("Festival de Teatro em BH", eixo="cultura", tema="cultura", horas=3),
        noticia("Ônibus para o Teatro", eixo="cultura", tema="cultura", horas=4),
    ]
    semana = em_alta.em_alta(noticias, AGORA)["7d"]["bh"]
    cultura = {a["termo"]: a["noticias"] for a in semana["eixos"]["cultura"]}
    assert cultura["Teatro"] == [5, 6, 7]
    assert "ônibus" not in cultura  # uma notícia só, na Cultura
    assert semana["eixos"]["politica"] == []
    assert "eixos" not in em_alta.em_alta(noticias, AGORA)["24h"]["bh"]


def test_cada_epico_tem_os_seus_assuntos():
    cidade = ("direito_a_cidade",)
    noticias = [
        noticia("Greve de ônibus em BH", epicos=cidade),
        noticia("Motoristas mantêm greve de ônibus", epicos=cidade),
        noticia("Greve de professores na rede estadual", epicos=("redes_humanas",)),
        noticia("Professores fazem nova greve", epicos=("redes_humanas",)),
        noticia("Ônibus lotados no centro", horas=200, epicos=cidade),
    ]
    semana = em_alta.em_alta(noticias, AGORA)["7d"]["bh"]
    assert {t["termo"]: t["n"] for t in semana["termos"]}["greve"] == 4
    [onibus] = semana["epicos"]["direito_a_cidade"]
    assert (onibus["termo"], onibus["n"]) == ("greve de ônibus", 2)
    # A lista de notícias do assunto, no épico, vale para qualquer data.
    assert onibus["noticias"] == [0, 1]
    # A greve do ônibus não entra na contagem da greve de professores.
    redes = {t["termo"]: t["n"] for t in semana["epicos"]["redes_humanas"]}
    assert redes == {"greve": 2, "professores": 2}
