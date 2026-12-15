import pytest

from pipeline import classificar


def noticia(
    titulo, url="https://jornal.example/x", instancias=("bh", "mg"), linha_fina=None, fonte="x"
):
    return {
        "titulo": titulo, "url": url, "instancias": list(instancias),
        "linha_fina": linha_fina, "source_id": fonte,
    }  # fmt: skip


@pytest.mark.parametrize(
    ("dados", "esperado"),
    [
        (noticia("Câmara de BH aprova projeto"), "bh"),
        (noticia("Belga renuncia", instancias=(), fonte="dw"), "mundo"),
        (noticia("Alemanha e Brasil assinam acordo", instancias=(), fonte="dw"), "br"),
        (noticia("Chuva forte", url="https://jornal.example/chuva-em-bh"), "bh"),
        (noticia("Chuva forte", linha_fina="Temporal atinge Belo Horizonte"), "bh"),
        (noticia("Sessão aprova projeto", instancias=["bh"]), "bh"),
        (noticia("Nova Lima abre concurso"), "bh"),  # o entorno conta como BH
        (noticia("Ônibus pega fogo em Contagem"), "bh"),
        (noticia("Começa a contagem dos votos"), "br"),
        (noticia("Deputado mineiro assume cargo"), "mg"),
        (noticia("Governo entrega obra", instancias=["mg"]), "mg"),
        (noticia("Corredor revitaliza margens do Arrudas", instancias=["mg"]), "bh"),
        (noticia("Dólar fecha em alta"), "br"),
        (noticia("Debate sobre o BHTE"), "br"),
        (noticia("União Europeia aprova lei de IA"), "mundo"),
        (noticia("Clima", url="https://x.example/internacional/noticia/1"), "mundo"),
    ],
)
def test_lugar(dados, esperado):
    assert classificar.lugar(dados) == esperado


GERAIS = "https://www.em.com.br/gerais/2026/12/1-x.html"
CULTURA = "https://www.em.com.br/cultura/2026/12/1-x.html"


@pytest.mark.parametrize(
    ("dados", "esperado"),
    [
        (noticia("Plenário vota projeto", fonte="cmbh_noticias"), ("politica", "camara")),
        (noticia("X", url="https://www.em.com.br/politica/1"), ("politica", "noticias")),
        (noticia("Vereadores discutem tarifa", url=GERAIS), ("politica", "noticias")),
        (noticia("Motoristas de ônibus marcam greve", url=GERAIS), ("economia", "transporte")),
        (noticia("Prédio é revitalizado no Centro", url=GERAIS), ("economia", "obras")),
        (noticia("Savassi ganha projeto de segurança", url=GERAIS), ("economia", "seguranca")),
        (noticia("Homem é preso no Centro", url=GERAIS), ("economia", "ocorrencias")),
        (noticia("Previsão do tempo para hoje", url=GERAIS), ("economia", "ocorrencias")),
        (noticia("Papai Noel é ameaçado", url=GERAIS), ("economia", "ocorrencias")),
        # Falar de crime numa lei é política pública, não ocorrência.
        (noticia("Campanha ajuda vítimas de tráfico", url=GERAIS), ("economia", "outros")),
        (noticia("Museu abre as portas", url=GERAIS), ("cultura", "noticias")),
        (noticia("Orquestra pode acabar", url=CULTURA), ("cultura", "noticias")),
        (noticia("Atriz aposta em nova franja", url=CULTURA), ("cultura", "famosos")),
        (noticia("Fiemg prevê alta", fonte="diario_do_comercio"), ("economia", "economia")),
        (noticia("Avante pede liminar", fonte="o_fator"), ("politica", "noticias")),
        (noticia("Dólar cai", fonte="brazil_journal"), ("economia", "economia")),
        (noticia("Teatro abre inscrições", fonte="pbh_cultura"), ("cultura", "noticias")),
        (
            noticia("Bloco cancela desfile", url="https://x.example/carnaval/1"),
            ("cultura", "noticias"),
        ),
        # No Nexo, o assunto está na linha fina.
        (
            noticia(
                "Quais brigas o governo compra",
                fonte="nexo",
                linha_fina="Congresso avança em votações",
            ),
            ("politica", "noticias"),
        ),
        (
            noticia(
                "Uma história para além dos nomes",
                fonte="nexo",
                linha_fina="Em livro, pesquisadores revisitam a arte",
            ),
            ("cultura", "noticias"),
        ),
        (noticia("O que explica as mortes por calor", fonte="nexo"), ("economia", "outros")),
        (noticia("Eleições e quilombismo", fonte="nexo_pp"), ("politica", "noticias")),
        (noticia("Como garantir vagas nas escolas", fonte="nexo_pp"), ("economia", "educacao")),
        (noticia("Audiência em Arinos", fonte="almg_noticias"), ("politica", "noticias")),
        (noticia("Comissão debate ponte", fonte="camara_noticias"), ("politica", "noticias")),
        (noticia("IPCA fica em 0,36%", fonte="ibge_noticias"), ("economia", "economia")),
        (noticia("Sobremesa", fonte="rascunho"), ("cultura", "noticias")),
        (noticia("Primeiro-ministro belga renuncia", fonte="dw"), ("politica", "noticias")),
        (noticia("PIB de Minas cresce", fonte="fjp"), ("economia", "economia")),
        (noticia("Governo revê benefícios", fonte="obs_mineracao"), ("economia", "ambiente")),
        (noticia("O viaduto que mata quarteirões", fonte="caos_planejado"), ("economia", "obras")),
        (noticia("Mortes no campo", fonte="reporter_brasil"), ("economia", "outros")),
        (
            noticia("Emicida é confirmado", url="https://bhaz.com.br/guia-bhaz/x"),
            ("cultura", "noticias"),
        ),
        # Só fala de mercado imobiliário, mesmo quando o título não diz.
        (noticia("A Accor vai testar", fonte="metro_quadrado"), ("economia", "obras")),
    ],
)
def test_eixo_e_tema(dados, esperado):
    assert classificar.eixo_e_tema(dados) == esperado


@pytest.mark.parametrize(
    ("ementa", "esperado"),
    [
        ("Declara de utilidade pública a Associação Teste.", "homenagem"),
        ("Institui a Medalha Jovem Escritor.", "homenagem"),
        ("Confere ao Município de Teste o título de Capital do Queijo.", "homenagem"),
        ("Autoriza o Poder Executivo a doar ao Município de Teste o imóvel.", "rotina"),
        ("Dispõe sobre a desafetação do trecho de rodovia que especifica.", "rotina"),
        ("Institui a política estadual de saúde mental.", "regra"),
        ("Altera a Lei nº 1, que declara de utilidade pública.", "regra"),
        # Câmara de BH
        ("Dá o nome de Fulano à Rua 42, no Bairro Teste.", "homenagem"),
        (
            "Altera a Lei nº 1, que consolida legislação que institui datas comemorativas.",
            "homenagem",
        ),
        ("Abre créditos suplementares no valor de R$1.000,00.", "rotina"),
        ("Altera a distribuição dos cargos de provimento em comissão.", "rotina"),
        # Congresso
        ("Institui o mês de agosto como o Mês Nacional de Teste.", "homenagem"),
        ("Inscreve o nome de Fulana no Livro dos Heróis e Heroínas da Pátria.", "homenagem"),
        ("Reconhece como manifestação da cultura nacional a Festa Teste.", "homenagem"),
        ("Abre crédito extraordinário em favor do Ministério Teste.", "rotina"),
        ("Declara de utilidade pública, para desapropriação, o imóvel que especifica.", "rotina"),
        ("Declara de interesse social, para fins de desapropriação, o imóvel.", "rotina"),
        ("Acrescenta o capítulo Da Desapropriação Urbanística à Lei nº 1.", "regra"),
        ("Veda o uso de recursos para pagar cargos em comissão.", "regra"),
    ],
)
def test_natureza(ementa, esperado):
    assert classificar.natureza(ementa) == esperado


@pytest.mark.parametrize(
    ("ementa", "esperado"),
    [
        ("Institui a Política de Segurança das Escolas.", {"Educação", "Defesa e Segurança"}),
        ("Altera o Código Penal para punir a violência contra a mulher.",
         {"Direito Penal e Processual Penal", "Direitos Humanos e Minorias"}),
        ("Altera o Sistema Tributário Nacional.", {"Finanças Públicas e Orçamento"}),
        ("Dispõe sobre a permuta entre juízes.", set()),
    ],
)  # fmt: skip
def test_temas_da_lei(ementa, esperado):
    assert set(classificar.temas_da_lei(ementa)) == esperado


@pytest.mark.parametrize(
    ("titulo", "esperado"),
    [
        ("PBH abre licitação para obras de drenagem", "Em licitação"),
        ("PBH inicia nova etapa de obras no Trevo do Belvedere", "Em obra"),
        ("Obras de revitalização do campo são iniciadas", "Em obra"),
        ("Obra concluída no Beco Cabo Vicente", "Concluída"),
        ("PBH investe R$ 5 milhões em espaço de lazer", None),
    ],
)
def test_etapa_da_obra(titulo, esperado):
    assert classificar.etapa_da_obra(titulo) == esperado


def test_fonte_mundial_ignora_as_palavras_do_titulo():
    n = noticia("Minas e Belo Horizonte no relatório", instancias=[], fonte="onu_news")
    assert classificar.lugar(n) == "mundo"
    assert classificar.eixo_e_tema(n) == ("politica", "onu")
    assert classificar.idioma(n) == "pt"
    assert classificar.idioma(noticia("Museum", fonte="art_newspaper")) == "en"
    assert classificar.idioma(noticia("Outra")) == "pt"
