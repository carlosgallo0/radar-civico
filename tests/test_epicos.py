from pathlib import Path

import pytest
import yaml

from pipeline import cobertura, epicos, exportar

RAIZ = Path(__file__).parent.parent
TAXONOMIA = yaml.safe_load(epicos.TAXONOMIA.read_text(encoding="utf-8"))


def subtemas(titulo, linha_fina=None):
    return {s: p for e in epicos.marcar(titulo, linha_fina) for s, p in e["subtemas"].items()}


# --- A taxonomia ---------------------------------------------------------------------------


def test_os_cinco_epicos_na_ordem_do_briefing():
    assert [e["nome"] for e in TAXONOMIA["epicos"]] == [
        "Direito à cidade",
        "Saneamento e clima",
        "IA e trabalho",
        "Orçamento e gestão",
        "Redes humanas",
    ]


def test_cada_epico_tem_de_dois_a_quatro_subtemas_e_uma_ficha():
    for e in TAXONOMIA["epicos"]:
        assert 2 <= len(e["subtemas"]) <= 4, e["id"]
        assert e["pergunta"]
        assert (RAIZ / e["ficha"]).exists(), e["ficha"]


def test_ids_unicos():
    ids = [s["id"] for e in TAXONOMIA["epicos"] for s in e["subtemas"]]
    ids += [e["id"] for e in TAXONOMIA["epicos"]]
    assert len(ids) == len(set(ids))


def test_toda_palavra_vira_padrao_valido():
    tax = epicos.ler()
    assert len(tax.subtemas) == sum(len(e["subtemas"]) for e in TAXONOMIA["epicos"])


EXEMPLOS = [
    (s["id"], exemplo)
    for e in TAXONOMIA["epicos"]
    for s in e["subtemas"]
    for exemplo in s.get("exemplos") or []
]


@pytest.mark.parametrize(("subtema", "titulo"), EXEMPLOS)
def test_exemplos_da_taxonomia_caem_no_subtema(subtema, titulo):
    assert subtema in subtemas(titulo)


# --- A marcação ----------------------------------------------------------------------------


def test_normalizar_tira_acento_e_pontuacao():
    assert epicos.normalizar("Falta d'água no Barreiro!") == "falta d agua no barreiro"


def test_dia_da_semana_nao_e_feira():
    assert "conviver_cidade" not in subtemas("Câmara vota o orçamento na sexta-feira")
    assert "conviver_cidade" in subtemas("Feira hippie volta à Afonso Pena")


def test_asterisco_aceita_qualquer_final_e_ignora_acento():
    assert "moradia" in subtemas("Aluguéis sobem acima da inflação em BH")
    assert "moradia" in subtemas("ALUGUEL MAIS CARO")


def test_sigla_respeita_maiusculas():
    assert "ia_disrupcao" in subtemas("Prefeitura testa IA no atendimento")
    assert "ia_disrupcao" not in subtemas("Ele ia para a escola de ônibus")


def test_palavra_inteira():
    # Sem asterisco, vale só a palavra exata: "renda" não pega "rendado".
    assert "emprego_renda" not in subtemas("Oficina de rendado em Sabará")


def test_greve_de_onibus_e_mobilidade_e_trabalho():
    marcados = epicos.marcar("Greve de ônibus para BH nesta segunda")
    assert [(e["epico"], e["subtemas"]) for e in marcados] == [
        ("direito_a_cidade", {"mobilidade": 1.0}),
        ("ia_trabalho", {"emprego_renda": 1.0}),
    ]


def test_linha_fina_pesa_menos_que_o_titulo():
    [so_linha_fina] = epicos.marcar("Prefeito fala à imprensa", "Tema foi o aluguel social")
    assert so_linha_fina["peso"] == epicos.PESO_LINHA_FINA
    [no_titulo] = epicos.marcar("Aluguel social sobe", "Prefeito fala do aluguel")
    assert no_titulo["peso"] == epicos.PESO_TITULO


def test_epico_nao_precisa_cobrir_tudo():
    assert epicos.marcar("Valdemar defende Nikolas em meio à crise no partido") == []


# --- Exportação e cobertura ----------------------------------------------------------------


def noticia(titulo, url="https://x.example/1", fonte="o_fator"):
    return {"source_id": fonte, "titulo": titulo, "linha_fina": None, "url": url,
            "publicado_em": exportar.datetime.now(exportar.UTC), "instancias": ["bh"]}  # fmt: skip


def test_noticia_exportada_leva_os_epicos():
    n = exportar.preparar_noticia(noticia("Câmara de BH aprova a LOA de 2027"))
    assert [e["epico"] for e in n["epicos"]] == ["orcamento_gestao"]


def test_ocorrencia_fica_sem_epico():
    n = noticia("Homem é preso após homicídio no bairro Santa Efigênia")
    assert exportar.preparar_noticia(n)["tema"] == "ocorrencias"
    assert exportar.preparar_noticia(n)["epicos"] == []


def test_relatorio_de_cobertura():
    dados = {
        "atualizado_em": "2026-12-12T15:00:00+00:00",
        "noticias": [
            {"titulo": "Tarifa zero chega a mais cidades", "lugar": "br", "eixo": "economia",
             "tema": "transporte"},
            {"titulo": "Valdemar defende Nikolas", "lugar": "br", "eixo": "politica",
             "tema": "noticias"},
            {"titulo": "Homicídio no Barreiro", "lugar": "bh", "eixo": "economia",
             "tema": "ocorrencias"},
        ],
        "leis": [
            {"ementa": "Dá nome a praça no bairro Santo Antônio", "lugar": "bh",
             "natureza": "homenagem"},
            {"ementa": "Dispõe sobre o IPTU de 2027", "lugar": "bh", "natureza": "muda regra"},
        ],
    }  # fmt: skip
    texto = cobertura.relatorio(dados)
    assert "3 itens (2 notícias e 1 projetos e leis)" in texto
    assert "**Com ao menos um épico:** 2 (67%)" in texto
    assert "| Direito à cidade | 1 | 0 | 1 | 33% |  |" in texto
    assert "- br · notícia · Valdemar defende Nikolas" in texto


# --- Decisões de 12/12/2026 (ADR 0013) -----------------------------------------------------


def test_saude_esta_em_vida_longa():
    assert "vida_longa" in subtemas("Fila de cirurgia no SUS cresce em BH")
    assert not any(s["id"] == "saude" for e in TAXONOMIA["epicos"] for s in e["subtemas"])


def test_macroeconomia_em_orcamento_e_gestao():
    [marca] = epicos.marcar("Dólar fecha em alta e Ibovespa cai")
    assert (marca["epico"], list(marca["subtemas"])) == ("orcamento_gestao", ["macroeconomia"])


def test_alerta_de_chuva_e_clima_mas_crime_nao_tem_epico():
    chuva = epicos.da_noticia("BH em alerta para chuva forte", None, "ocorrencias")
    assert [e["epico"] for e in chuva] == ["saneamento_clima"]
    # A greve cairia em Mobilidade, mas o tema de ocorrências só aceita Saneamento e clima.
    assert epicos.da_noticia("Ônibus pega fogo durante greve", None, "ocorrencias") == []
    assert epicos.da_noticia("Cantor lança disco sobre aluguel", None, "famosos") == []


def test_rios_urbanos_sao_conviver_na_cidade_e_saneamento():
    assert {"conviver_cidade", "saneamento"} <= subtemas(
        "Corredor revitaliza margens do Arrudas"
    ).keys()
    assert "saneamento" in subtemas("Decisão sobre o Enquadramento da Bacia do Rio das Velhas")
    # Ribeirão sozinho não basta: Ribeirão das Neves é cidade.
    assert not subtemas("Ribeirão das Neves abre inscrições")


def test_o_site_recebe_nomes_e_subtemas_na_ordem():
    site = epicos.para_o_site()
    assert [e["id"] for e in site] == [e["id"] for e in TAXONOMIA["epicos"]]
    assert site[4]["subtemas"][1] == {"id": "aprendizado_atencao", "nome": "Aprendizado e atenção"}
    assert "\n" not in site[0]["pergunta"]
