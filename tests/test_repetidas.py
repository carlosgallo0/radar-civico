from pipeline.repetidas import chaves, grupos, juntar


def noticia(titulo, fonte, data, url=None):
    return {"titulo": titulo, "fonte": fonte, "data": data, "url": url or f"{fonte}/{titulo}"}


def titulos(lista):
    return [n["titulo"] for n in lista]


def test_mesmo_titulo_em_dois_veiculos_vira_um_cartao_com_tambem():
    ab = noticia(
        "STF forma maioria contra delegados em gabinetes",
        "agencia_brasil",
        "2026-12-13T10:00:00+00:00",
        "https://ab/1",
    )
    dc = noticia(
        "STF forma maioria contra delegados em gabinetes",
        "diario_do_comercio",
        "2026-12-13T11:30:00+00:00",
        "https://dc/1",
    )
    saida = juntar([dc, ab])
    assert len(saida) == 1
    assert saida[0]["fonte"] == "agencia_brasil"  # quem publicou primeiro
    assert saida[0]["tambem"] == [{"fonte": "diario_do_comercio", "url": "https://dc/1"}]


def test_titulo_reescrito_com_as_mesmas_palavras():
    em = noticia(
        "Queda de árvore interdita totalmente a BR-381, em Sabará",
        "estado_de_minas",
        "2026-12-12T08:00:00+00:00",
    )
    ot = noticia(
        "BR-381 é totalmente interditada após queda de árvore em Sabará",
        "o_tempo",
        "2026-12-12T08:40:00+00:00",
    )
    assert len(juntar([em, ot])) == 1


def test_numeros_diferentes_separam():
    sab = noticia(
        "Previsão do tempo em BH: veja o que esperar deste sábado (12/12)",
        "estado_de_minas",
        "2026-12-12T06:00:00+00:00",
    )
    dom = noticia(
        "Previsão do tempo em BH para este domingo (13/12): veja o que esperar",
        "o_tempo",
        "2026-12-13T06:00:00+00:00",
    )
    assert len(juntar([sab, dom])) == 2


def test_parecidas_mas_de_outra_cidade_ficam_separadas():
    bh = noticia(
        "BH tem alerta de chuva forte, com risco de alagamentos e vendavais",
        "estado_de_minas",
        "2026-12-12T15:00:00+00:00",
    )
    contagem = noticia(
        "Contagem amplia alerta para chuva forte com risco de alagamentos",
        "o_tempo",
        "2026-12-12T15:30:00+00:00",
    )
    assert len(juntar([bh, contagem])) == 2


def test_longe_no_tempo_nao_junta():
    a = noticia(
        "Anvisa suspende suplementos e proíbe venda de coxinha",
        "agencia_brasil",
        "2026-12-01T10:00:00+00:00",
    )
    b = noticia(
        "Anvisa suspende suplementos e proíbe venda de coxinha",
        "o_tempo",
        "2026-12-05T10:00:00+00:00",
    )
    assert len(juntar([a, b])) == 2


def test_no_mesmo_veiculo_so_quase_identicas():
    irmas = [
        noticia(
            "Os senadores do PL que votaram a favor do ajuste fiscal de Lula",
            "estado_de_minas",
            "2026-12-12T10:00:00+00:00",
        ),
        noticia(
            "Confira os deputados do PL que votaram a favor do ajuste fiscal do Lula",
            "estado_de_minas",
            "2026-12-12T11:00:00+00:00",
        ),
    ]
    assert len(juntar(irmas)) == 2
    corrigida = [
        noticia(
            "Motoristas de ônibus de BH decretam greve a partir de sgunda-feira (13/12)",
            "estado_de_minas",
            "2026-12-11T10:00:00+00:00",
        ),
        noticia(
            "Motoristas de ônibus de BH decretam greve a partir de segunda-feira (13/12)",
            "estado_de_minas",
            "2026-12-11T10:05:00+00:00",
        ),
    ]
    saida = juntar(corrigida)
    assert len(saida) == 1
    assert "tambem" not in saida[0]  # o mesmo veículo não aparece como "também em"


def test_um_titulo_parecido_com_dois_nao_junta_os_dois():
    """Câmara e Senado aprovam a mesma PEC em dias diferentes: são duas notícias."""
    lista = [
        noticia(
            "Senado aprova PEC do ajuste fiscal; texto segue para Câmara",
            "agencia_brasil",
            "2026-12-10T20:00:00+00:00",
        ),
        noticia(
            "Senado aprova PEC do ajuste fiscal; texto segue para Câmara",
            "diario_do_comercio",
            "2026-12-10T20:30:00+00:00",
        ),
        noticia(
            "Câmara aprova PEC do ajuste fiscal; texto vai à promulgação",
            "senado_noticias",
            "2026-12-11T22:00:00+00:00",
        ),
        noticia(
            "Câmara aprova PEC do ajuste fiscal em segundo turno; texto segue para a promulgação",
            "o_tempo",
            "2026-12-11T22:10:00+00:00",
        ),
    ]
    assert sorted(map(len, grupos(lista))) == [2, 2]
    assert titulos(juntar(lista)) == [
        "Senado aprova PEC do ajuste fiscal; texto segue para Câmara",
        "Câmara aprova PEC do ajuste fiscal; texto vai à promulgação",
    ]


def test_mantem_a_ordem_e_o_resto():
    lista = [
        noticia("Greve de ônibus é suspensa em BH", "o_tempo", "2026-12-14T12:00:00+00:00"),
        noticia(
            "Brasil terá CEP Digital para identificar endereços",
            "diario_do_comercio",
            "2026-12-14T11:00:00+00:00",
        ),
        noticia(
            "Brasil terá CEP Digital para identificar endereços",
            "agencia_brasil",
            "2026-12-14T10:00:00+00:00",
        ),
    ]
    assert titulos(juntar(lista)) == [
        "Greve de ônibus é suspensa em BH",
        "Brasil terá CEP Digital para identificar endereços",
    ]
    assert juntar(lista)[1]["fonte"] == "agencia_brasil"


def test_chaves_sem_acento_e_sem_palavras_vazias():
    assert chaves("A investigação das Obras") == {"investi", "obra"}
