"""Catálogo de fontes: docs/fontes_iniciais.yaml é a verdade; a tabela `source` é o espelho."""

import traceback
from pathlib import Path
from typing import Annotated, Literal

import psycopg
import yaml
from pydantic import BaseModel, BeforeValidator

from connectors.agenda_bh import ConectorAgendaBH
from connectors.almg import ConectorAlmg
from connectors.almg_composicao import ConectorAlmgComposicao
from connectors.ana_sar import ConectorAnaSar
from connectors.base import Conector
from connectors.bcb import ConectorBcb
from connectors.camara_composicao import ConectorCamaraComposicao
from connectors.camara_deputados import ConectorCamaraDeputados
from connectors.camara_votacoes import ConectorCamaraVotacoes
from connectors.casas import CASAS, ConectorCasa
from connectors.centros_culturais import ConectorCentrosCulturais
from connectors.cine_santa_tereza import ConectorCineSantaTereza
from connectors.cineart import ConectorCineart
from connectors.cinemas import CINEMAS, ConectorCinema
from connectors.cmbh import ConectorCmbh
from connectors.cmbh_comissoes import ConectorCmbhComissoes
from connectors.cmbh_plenario import ConectorCmbhPlenario
from connectors.cmbh_vereadores import ConectorCmbhVereadores
from connectors.copasa import ConectorCopasa
from connectors.culturaliza import ConectorCulturaliza
from connectors.dom_bh import ConectorDomBH
from connectors.emendas_mg import ConectorEmendasMG
from connectors.emendas_pix import ConectorEmendasPix
from connectors.eventos_licenciados import ConectorEventosLicenciados
from connectors.feeds import ConectorFeeds
from connectors.gasto_bh import ConectorGastoBH
from connectors.http import ClienteEducado
from connectors.ibge import ConectorIbge
from connectors.imagens import LEITORES
from connectors.indicadores_bh import ConectorIndicadoresBH, ConectorRuaBH
from connectors.inmet import ConectorInmet
from connectors.inmet_historico import ConectorInmetHistorico
from connectors.nobel import ConectorNobel
from connectors.nytimes import ConectorNytimes
from connectors.ouvidoria_bh import ConectorOuvidoriaBH
from connectors.palacio_artes import ConectorPalacioArtes
from connectors.sejusp import ConectorSejusp
from connectors.senado import ConectorSenado
from connectors.senado_composicao import ConectorSenadoComposicao
from connectors.senado_votacoes import ConectorSenadoVotacoes
from connectors.siconfi import ConectorSiconfi

CATALOGO = Path(__file__).parent.parent / "docs" / "fontes_iniciais.yaml"

Lista = Annotated[list[str], BeforeValidator(lambda v: [v] if isinstance(v, str) else v)]
TextoOuNada = Annotated[str | None, BeforeValidator(lambda v: v or None)]


class Fonte(BaseModel):
    id: str
    nome: str
    tipo: str
    url: TextoOuNada = None
    pilares: Lista = []
    instancia: Lista = []
    espectro: TextoOuNada = None
    pago: bool | None = None
    cron: str | None = None
    onda: str | None = None
    ativo: bool = False
    coleta: str | None = None
    # Pula a rodada se a última coleta boa for mais nova que isso. O padrão dá umas 4 por dia,
    # embora o GitHub seja chamado mais vezes (ele costuma perder horários).
    intervalo_horas: int = 1

    # Só para as fontes lidas por ConectorFeeds
    feeds: list[str] = []
    formato: Literal["rss", "sitemap"] = "rss"
    secoes: list[str] = []
    max_dias_sem_novidade: int = 7
    sem_linha_fina: bool = False
    pular_categorias: list[str] = []
    pode_vir_vazio: bool = False

    # A fonte não deixa arquivar: depois disso, a notícia sai do banco, e o backup não a leva.
    prazo_dias: int | None = None


def carregar(caminho: Path = CATALOGO) -> list[Fonte]:
    dados = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    return [Fonte(**f) for f in dados["fontes"]]


def ativas(fontes: list[Fonte]) -> list[Fonte]:
    return [f for f in fontes if f.ativo]


def criar_conector(fonte: Fonte, cliente: ClienteEducado) -> Conector:
    proprios = {
        "almg": ConectorAlmg,
        "almg_composicao": ConectorAlmgComposicao,
        "cmbh": ConectorCmbh,
        "cmbh_plenario": ConectorCmbhPlenario,
        "cmbh_comissoes": ConectorCmbhComissoes,
        "cmbh_vereadores": ConectorCmbhVereadores,
        "dom_bh": ConectorDomBH,
        "camara_deputados": ConectorCamaraDeputados,
        "senado": ConectorSenado,
        "camara_composicao": ConectorCamaraComposicao,
        "camara_votacoes": ConectorCamaraVotacoes,
        "senado_composicao": ConectorSenadoComposicao,
        "senado_votacoes": ConectorSenadoVotacoes,
        "agenda_bh": ConectorAgendaBH,
        "eventos_licenciados": ConectorEventosLicenciados,
        "centros_culturais": ConectorCentrosCulturais,
        "culturaliza": ConectorCulturaliza,
        "cineart": ConectorCineart,
        "palacio_artes": ConectorPalacioArtes,
        "cine_santa_tereza": ConectorCineSantaTereza,
        "nobel": ConectorNobel,
        "nytimes": ConectorNytimes,
        "inmet": ConectorInmet,
        "siconfi": ConectorSiconfi,
        "emendas_pix": ConectorEmendasPix,
        "emendas_mg": ConectorEmendasMG,
        "gasto_bh": ConectorGastoBH,
        "bcb_sgs": ConectorBcb,
        "ibge_sidra": ConectorIbge,
        "sejusp": ConectorSejusp,
        "indicadores_bh": ConectorIndicadoresBH,
        "rua_bh": ConectorRuaBH,
        "ouvidoria_bh": ConectorOuvidoriaBH,
        "copasa": ConectorCopasa,
        "ana_sar": ConectorAnaSar,
        "inmet_historico": ConectorInmetHistorico,
    }
    if fonte.id in proprios:
        return proprios[fonte.id](fonte.id, cliente)
    if fonte.id in CINEMAS:
        return ConectorCinema(fonte.id, cliente)
    if fonte.id in CASAS:
        return ConectorCasa(fonte.id, cliente, **CASAS[fonte.id])
    if fonte.feeds:
        return ConectorFeeds(
            name=fonte.id,
            feeds=fonte.feeds,
            cliente=cliente,
            formato=fonte.formato,
            secoes=fonte.secoes,
            max_dias_sem_novidade=fonte.max_dias_sem_novidade,
            ler_foto=LEITORES.get(fonte.id),
            sem_linha_fina=fonte.sem_linha_fina,
            pular_categorias=fonte.pular_categorias,
            pode_vir_vazio=fonte.pode_vir_vazio,
        )
    raise ValueError(f"A fonte {fonte.id} está ativa, mas não tem conector")


def sincronizar(conn: psycopg.Connection, fontes: list[Fonte]) -> None:
    """Uma fonte mal cadastrada não atrapalha as outras: só ela fica como estava."""
    for f in fontes:
        try:
            _gravar_fonte(conn, f)
        except (psycopg.IntegrityError, psycopg.DataError):
            traceback.print_exc()
    conn.execute(
        "update civico.source set ativo = false where id <> all(%s)", ([f.id for f in fontes],)
    )


def _gravar_fonte(conn: psycopg.Connection, f: Fonte) -> None:
    conn.execute(
        """
        insert into civico.source (id, nome, tipo, url, pilares_padrao, instancias,
                                   espectro, pago, cron, onda, ativo, notas)
        values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        on conflict (id) do update set
          nome = excluded.nome, tipo = excluded.tipo, url = excluded.url,
          pilares_padrao = excluded.pilares_padrao, instancias = excluded.instancias,
          espectro = excluded.espectro, pago = excluded.pago, cron = excluded.cron,
          onda = excluded.onda, ativo = excluded.ativo, notas = excluded.notas,
          atualizado_em = now()
        """,
        (f.id, f.nome, f.tipo, f.url, f.pilares, f.instancia,
         f.espectro, f.pago, f.cron, f.onda, f.ativo, f.coleta),
    )  # fmt: skip
