"""Escreve site/src/data/radar.json, de onde o site é montado.

O site lê esse arquivo só na hora de ser construído: o banco continua fechado para o público.
"""

import json
import sys
import traceback
from collections import Counter
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import psycopg
from psycopg.rows import dict_row

from connectors.casas import CASAS
from connectors.imagens import LEITORES
from connectors.leis import eh_parlamentar, especie, rotulo
from pipeline import (
    banco,
    camara,
    casos,
    classificar,
    composicao,
    contas,
    cultura,
    em_alta,
    emendas,
    emendas_mg,
    epicos,
    etiquetas,
    gasto,
    painel,
    parlamentos,
    regioes,
    repetidas,
    rios,
    titulos,
)

BRASILIA = timezone(timedelta(hours=-3))
# fonte → (lugar, nome da casa quando o lugar tem mais de uma)
CASAS_LEGISLATIVAS = {
    "cmbh": ("bh", None),
    "cmbh_plenario": ("bh", None),
    "almg": ("mg", None),
    "camara_deputados": ("br", "Câmara"),
    "senado": ("br", "Senado"),
}
# O site mostra duas colunas por lugar: projetos, e leis com decretos.
LEIS_POR_COLUNA = 100
DESTINO = Path(__file__).parent.parent / "site" / "src" / "data" / "radar.json"


def legiveis(linhas: list[dict], preparar: Callable[[dict], Any]) -> list[dict]:
    """Só as linhas que dá para preparar: um registro estragado não derruba o site inteiro."""
    boas = []
    for linha in linhas:
        try:
            preparar(linha)
        except Exception:
            print(f"Registro ilegível, ignorado: {linha.get('url')}", file=sys.stderr)
            traceback.print_exc()
        else:
            boas.append(linha)
    return boas


# Crime, acidente e fofoca não ganham foto: expõem gente comum.
SEM_FOTO = {"ocorrencias", "famosos"}


def preparar_noticia(
    n: dict[str, Any], fotos: dict[str, dict[str, Any]] | None = None
) -> dict[str, Any]:
    eixo, tema = classificar.eixo_e_tema(n)
    lugar = classificar.lugar(n)
    return {
        "titulo": n["titulo"],
        "linha_fina": n["linha_fina"],
        "url": n["url"],
        "fonte": n["source_id"],
        "data": n["publicado_em"].isoformat(),
        "lugar": lugar,
        "eixo": eixo,
        "tema": tema,
        "idioma": classificar.idioma(n),
        "epicos": etiquetas.marcar_epicos(n.get("etiquetas") or [], tema)
        if n["source_id"] == etiquetas.FONTE
        else epicos.da_noticia(n["titulo"], n["linha_fina"], tema),
        "rios": rios.da_noticia(n["titulo"], n["linha_fina"], lugar, tema),
        **cultura.foto({} if tema in SEM_FOTO else (fotos or {}).get(n["url"], {})),
    }


def preparar_lei(linha: dict[str, Any]) -> dict[str, Any]:
    dados = linha["payload"]
    lugar, casa = CASAS_LEGISLATIVAS[linha["fonte"]]
    texto = f"{dados['ementa']} {dados.get('palavras_chave', '')}"
    lei = {
        "rotulo": rotulo(dados),
        "especie": especie(dados["sigla"]),
        "lugar": lugar,
        "casa": casa if especie(dados["sigla"]) == "projeto" else None,
        "ementa": dados["ementa"],
        "resumo": dados["resumo"],
        "autores": [
            {**a, "parlamentar": a.get("parlamentar", eh_parlamentar(a["nome"]))}
            for a in dados["autores"]
        ],
        "situacao": dados["situacao"],
        "temas": dados["temas"] or classificar.temas_da_lei(texto),
        "data": date.fromisoformat(dados["data"]).isoformat(),
        "url": linha["url"],
        "natureza": classificar.natureza(dados["ementa"]),
        "epicos": []
        if classificar.natureza(dados["ementa"]) == "homenagem"
        else epicos.marcar(dados["ementa"]),
    }
    # O título curto e os épicos escritos à mão (docs/leis_titulos.yaml).
    return titulos.aplicar(lei)


def escolher_leis(linhas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Os textos mais recentes de cada lugar, sem repetir o que passou por duas casas."""
    textos: dict[tuple, dict[str, Any]] = {}
    quantos: Counter[tuple] = Counter()
    for linha in sorted(linhas, key=lambda linha: linha["payload"]["data"], reverse=True):
        lei = preparar_lei(linha)
        # Um projeto que vai do Senado para a Câmara leva o número junto: vale a última notícia.
        chave = (lei["lugar"], lei["rotulo"])
        coluna = (lei["lugar"], lei["especie"] == "projeto")
        if chave not in textos and quantos[coluna] < LEIS_POR_COLUNA:
            textos[chave] = lei
            quantos[coluna] += 1
    return list(textos.values())


def preparar_camara(vereadores: list, comissoes: list, leis: list, hoje: date) -> dict[str, Any]:
    """Comissões e vereadores de BH. Se algo der errado aqui, o resto do site sai igual."""
    de_bh = [linha for linha in leis if linha["fonte"] in ("cmbh", "cmbh_plenario")]
    try:
        return camara.preparar(vereadores, comissoes, de_bh, hoje)
    except Exception:
        print("Câmara de BH: comissões e vereadores ficaram de fora", file=sys.stderr)
        traceback.print_exc()
        return camara.preparar([], [], [], hoje)


def com_partido_em_bh(leis: list[dict], vereadores: list[dict]) -> list[dict]:
    """A Câmara de BH não diz o partido de quem assina: a lista dos vereadores diz."""
    partidos = camara.partidos_por_nome(vereadores)
    return [
        {**lei, "autores": camara.com_partido(lei["autores"], partidos)}
        if lei["lugar"] == "bh"
        else lei
        for lei in leis
    ]


# As fontes do Executivo têm um bloco só delas, fora da lista de notícias.
EXECUTIVO = {"pbh_obras": "obra", "pbh_noticias": "governo"}


def preparar_executivo(n: dict[str, Any]) -> dict[str, Any]:
    tipo = EXECUTIVO[n["source_id"]]
    return {
        "tipo": tipo,
        "titulo": n["titulo"],
        "url": n["url"],
        "data": n["publicado_em"].isoformat(),
        "etapa": classificar.etapa_da_obra(n["titulo"]) if tipo == "obra" else None,
        "rios": rios.da_noticia(n["titulo"], None, "bh"),
    }


# Atos do Diário Oficial de BH: só os da última semana, e no máximo tantos, para o radar.json
# não crescer à toa. O resto fica no banco e no próprio DOM.
DIARIO_DIAS = 7
DIARIO_MAXIMO = 150


def preparar_diario(linha: dict[str, Any]) -> dict[str, Any]:
    dados = linha["payload"]
    return {
        "tipo": "diario",
        "titulo": dados["resumo"] or dados["numero"],
        "url": linha["url"],
        "data": date.fromisoformat(dados["data"]).isoformat(),
        "etapa": None,
        "categoria": dados["categoria"],
        "numero": dados["numero"],
        "orgao": dados["orgao"],
    }


def preparar_nobel(linhas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Só o ano mais recente, com o de Literatura na frente."""
    premios = [{**linha["payload"], "url": linha["url"]} for linha in linhas]
    ultimo = max((p["ano"] for p in premios), default=None)
    do_ano = [p for p in premios if p["ano"] == ultimo]
    return sorted(do_ano, key=lambda p: (p["categoria"] != "Literatura", p["categoria"]))


def preparar_previsao(linhas: list[dict[str, Any]], hoje: date) -> list[dict[str, Any]]:
    return [
        dia
        for linha in linhas
        for dia in linha["payload"]["dias"]
        if dia["dia"] >= hoje.isoformat()
    ]


# Na ordem em que aparecem no site.
INDICADORES = (
    "selic",
    "dolar",
    "inflacao",
    "aluguel",
    "desemprego",
    "renda",
    "renda_homens",
    "renda_mulheres",
)


def preparar_numeros(linhas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Um número por indicador e lugar. Em BH e em Minas, vai junto o do Brasil, para comparar."""
    por_indicador = {linha["payload"]["indicador"]: linha for linha in linhas}
    numeros = []
    for indicador in INDICADORES:
        if indicador not in por_indicador:
            continue
        linha = por_indicador[indicador]
        dados = linha["payload"]
        antes = dados.get("antes") or {"valores": {}}
        numeros += [
            {
                "indicador": indicador,
                "lugar": lugar,
                "valor": dados["valores"][lugar],
                "brasil": dados["valores"].get("br") if lugar != "br" else None,
                "referencia": dados["referencia"],
                "url": linha["url"],
                # O mesmo número um período antes, para o site dizer o que mudou.
                "antes": {
                    "valor": antes["valores"][lugar],
                    "referencia": antes["referencia"],
                }
                if lugar in antes["valores"]
                else None,
            }
            for lugar in ("bh", "mg", "br")
            if lugar in dados["valores"]
        ]
    return numeros


def ler(conn: psycopg.Connection) -> dict[str, Any]:
    with conn.cursor(row_factory=dict_row) as cur:
        noticias = cur.execute(
            """
            select i.titulo, i.linha_fina, i.url, i.source_id, i.publicado_em, s.instancias
            from civico.item i join civico.source s on s.id = i.source_id
            where i.tipo = 'noticia' and s.ativo and i.url ~ '^https?://'
              and i.publicado_em between now() - interval '365 days' and now()
            order by i.publicado_em desc
            """
        ).fetchall()
        do_times = {
            linha["url"]: linha["payload"] for linha in _versoes_atuais(cur, etiquetas.FONTE)
        }
        noticias = [
            {**n, **{k: do_times.get(n["url"], {}).get(k) for k in ("etiquetas", "nomes")}}
            if n["source_id"] == etiquetas.FONTE
            else n
            for n in noticias
            if n["source_id"] != etiquetas.FONTE or etiquetas.secao(n["url"])
        ]
        # O site só mostra foto nas notícias da semana.
        fotos = cur.execute(
            """
            select distinct on (url) url, payload from civico.raw_item
            where source_id = any(%s) and payload ->> 'foto' is not null
              and coletado_em > now() - interval '10 days'
            order by url, coletado_em desc, id desc
            """,
            (list(LEITORES),),
        ).fetchall()
        leis = [
            {**linha, "fonte": fonte}
            for fonte in CASAS_LEGISLATIVAS
            for linha in _versoes_atuais(cur, fonte)
        ]
        eventos, filmes, palacio = (
            _versoes_atuais(cur, f) for f in ("agenda_bh", "cineart", "palacio_artes")
        )
        eventos += _versoes_atuais(cur, "cine_santa_tereza")
        casas = [linha for casa in CASAS for linha in _versoes_atuais(cur, casa)]
        licenciados = _versoes_atuais(cur, "eventos_licenciados")
        centros = _versoes_atuais(cur, "centros_culturais")
        # O feed do guia só tem as últimas publicações: sair dele não é cancelamento.
        guia = [{**linha, "sumiu": False} for linha in _versoes_atuais(cur, "culturaliza")]
        independentes = {
            nome: _versoes_atuais(cur, fonte)
            for fonte, nome in cultura.CINEMAS_INDEPENDENTES.items()
        }
        nobel = _versoes_atuais(cur, "nobel")
        previsao = _versoes_atuais(cur, "inmet")
        siconfi = _versoes_atuais(cur, "siconfi")
        pix = _versoes_atuais(cur, "emendas_pix")
        estaduais = _versoes_atuais(cur, "emendas_mg")
        pagamentos = _versoes_atuais(cur, "gasto_bh")
        numeros = [n for f in ("bcb_sgs", "ibge_sidra") for n in _versoes_atuais(cur, f)]
        do_painel = [n for f in painel.FONTES for n in _versoes_atuais(cur, f)]
        vereadores = _versoes_atuais(cur, "cmbh_vereadores")
        comissoes = _versoes_atuais(cur, "cmbh_comissoes")
        das_casas = {f: _versoes_atuais(cur, f) for f in parlamentos.FONTES}
        montado, partidos = ler_composicao(conn)
        diario = cur.execute(
            """
            select distinct on (url) url, payload from civico.raw_item
            where source_id = 'dom_bh' and coletado_em > now() - make_interval(days => %s)
            order by url, coletado_em desc, id desc
            """,
            (DIARIO_DIAS,),
        ).fetchall()
        fontes = cur.execute(
            "select id, nome, url, espectro from civico.source where ativo order by nome"
        ).fetchall()
    return montar(
        noticias,
        leis,
        eventos,
        filmes,
        independentes,
        palacio,
        casas,
        fontes,
        datetime.now(UTC),
        previsao,
        nobel,
        {linha["url"]: linha["payload"] for linha in fotos},
        siconfi,
        pix,
        pagamentos,
        numeros,
        diario,
        estaduais,
        cultura.ler_a_mao(),
        do_painel,
        vereadores,
        comissoes,
        composicao_bh=montado,
        partidos=partidos,
        licenciados=licenciados,
        centros=centros,
        guia=guia,
        das_casas=das_casas,
    )


def preparar_parlamentos(
    das_casas: dict[str, list], leis: list[dict], partidos: composicao.Partidos | None
) -> dict[str, Any]:
    """Assembleia, Câmara dos Deputados e Senado. Se algo der errado, o resto do site sai igual."""
    try:
        return parlamentos.preparar(das_casas, leis, partidos or composicao.Partidos.carregar())
    except Exception:
        print("Assembleia, Câmara dos Deputados e Senado ficaram de fora", file=sys.stderr)
        traceback.print_exc()
        return {}


def ler_composicao(conn: psycopg.Connection) -> tuple[dict, composicao.Partidos]:
    """Das tabelas; antes da migração (ou da primeira carga), direto dos retratos."""
    try:
        montado, partidos = composicao.ler(conn)
        if montado["atores"]:
            return montado, partidos
    except psycopg.errors.UndefinedTable:
        print("Composição: sem as tabelas, montada dos retratos", file=sys.stderr)
    partidos = composicao.Partidos.carregar()
    retratos = composicao.retratos(conn)
    eleitos, ajustes = composicao.carregar_eleitos(), composicao.carregar_ajustes()
    return composicao.montar(retratos, eleitos, partidos, ajustes), partidos


def preparar_composicao(
    vereadores: list[dict], montado: dict | None, partidos: composicao.Partidos | None
) -> tuple[list[dict], dict[str, Any], dict[str, Any]]:
    """Os vereadores com a sigla do site e o que a eleição conta, os partidos e a composição."""
    partidos = partidos or composicao.Partidos.carregar()
    try:
        bh = composicao.para_o_site(
            montado or composicao.montar([], [], partidos), composicao.carregar_eleitos()
        )
    except Exception:
        print("Composição da Câmara ficou de fora", file=sys.stderr)
        traceback.print_exc()
        bh = composicao.para_o_site(composicao.montar([], [], partidos), [])
    pessoas = composicao.com_dados_da_eleicao(vereadores, bh, partidos.sigla)
    return pessoas, partidos.para_o_site(), {"cmbh": bh}


def _versoes_atuais(cur: psycopg.Cursor, fonte: str) -> list[dict[str, Any]]:
    """O que a fonte disse por último sobre cada página, e se a página sumiu de lá.

    `comecou` é o dia de começo que a fonte já informou, agora ou antes.
    """
    return cur.execute(
        """
        select distinct on (r.url) r.url, r.payload,
               max(r.payload ->> 'inicio') over (partition by r.url) as comecou,
               coalesce(i.atualizado_em < ultima.inicio, false) as sumiu
        from civico.raw_item r
        left join civico.item i on i.source_id = r.source_id and i.url = r.url
        cross join (
          select max(inicio) as inicio from civico.run where source_id = %s and status = 'ok'
        ) ultima
        where r.source_id = %s
        order by r.url, r.coletado_em desc, r.id desc
        """,
        (fonte, fonte),
    ).fetchall()


def montar(
    noticias: list,
    leis: list,
    eventos: list,
    filmes: list,
    independentes: dict[str, list],
    palacio: list,
    casas: list,
    fontes: list,
    agora: datetime,
    previsao: list | None = None,
    nobel: list | None = None,
    fotos: dict[str, dict[str, Any]] | None = None,
    siconfi: list | None = None,
    pix: list | None = None,
    pagamentos: list | None = None,
    numeros: list | None = None,
    diario: list | None = None,
    estaduais: list | None = None,
    a_mao: list | None = None,
    do_painel: list | None = None,
    vereadores: list | None = None,
    comissoes: list | None = None,
    *,
    composicao_bh: dict | None = None,
    partidos: composicao.Partidos | None = None,
    licenciados: list | None = None,
    centros: list | None = None,
    guia: list | None = None,
    das_casas: dict[str, list] | None = None,
) -> dict[str, Any]:
    hoje = agora.astimezone(BRASILIA).date()
    noticias = legiveis(
        [n for n in noticias if n["source_id"] not in EXECUTIVO], preparar_noticia
    ) + legiveis([n for n in noticias if n["source_id"] in EXECUTIVO], preparar_executivo)
    leis = legiveis(leis, preparar_lei)
    da_camara = preparar_camara(vereadores or [], comissoes or [], leis, hoje)
    pessoas, cores, composicoes = preparar_composicao(
        da_camara["vereadores"], composicao_bh, partidos
    )
    da_camara["vereadores"] = pessoas
    da_camara["resumo"]["partidos"] = [
        {"sigla": s, "n": n}
        for s, n in Counter(p["partido"] for p in pessoas if p["partido"]).most_common()
    ]
    eventos, casas, licenciados, centros, guia = (
        legiveis(linhas, lambda x: cultura.preparar_eventos([x], hoje))
        for linhas in (eventos, casas, licenciados or [], centros or [], guia or [])
    )
    palacio = legiveis(palacio, lambda x: cultura.juntar_palacio([], [x], hoje))
    filmes = legiveis(filmes, lambda x: cultura.preparar_filmes([x], hoje))
    independentes = {
        nome: legiveis(f, lambda x: cultura.preparar_filmes([x], hoje))
        for nome, f in independentes.items()
    }
    previsao = legiveis(previsao or [], lambda x: preparar_previsao([x], hoje))
    nobel = legiveis(nobel or [], lambda x: preparar_nobel([x]))
    siconfi = legiveis(siconfi or [], lambda x: contas.preparar([x]))
    pix = legiveis(pix or [], lambda x: emendas.preparar([x]))
    estaduais = legiveis(estaduais or [], lambda x: emendas_mg.preparar([x]))
    pagamentos = legiveis(pagamentos or [], lambda x: gasto.preparar([x]))
    numeros = legiveis(numeros or [], lambda x: preparar_numeros([x]))
    do_painel = legiveis(do_painel or [], lambda x: painel.preparar([x]))
    diario = sorted(
        legiveis(diario or [], preparar_diario), key=lambda d: d["payload"]["data"], reverse=True
    )[:DIARIO_MAXIMO]

    agenda = cultura.juntar_casas(
        cultura.preparar_eventos(eventos, hoje), cultura.preparar_eventos(casas, hoje)
    )
    # Os que o dono cadastrou à mão (docs/agenda_a_mao.yaml) entram se a agenda não trouxe.
    agenda = cultura.juntar_casas(agenda, cultura.eventos_a_mao(a_mao or [], hoje))
    agenda = cultura.juntar_por_nome(agenda, cultura.preparar_centros(centros, hoje))
    agenda = cultura.juntar_por_nome(agenda, cultura.preparar_eventos(guia, hoje))
    agenda = cultura.juntar_por_nome(agenda, cultura.preparar_eventos(licenciados, hoje))
    # A mesma notícia em dois veículos vira um cartão só, antes do Em alta: senão um assunto
    # republicado por três jornais conta três vezes.
    da_imprensa = repetidas.juntar(
        [preparar_noticia(n, fotos) for n in noticias if n["source_id"] not in EXECUTIVO]
    )
    assuntos = em_alta.em_alta(da_imprensa, agora)
    etiquetas.por_nos_assuntos(
        assuntos, da_imprensa, {n["url"]: n.get("nomes") or [] for n in noticias}
    )
    return {
        "atualizado_em": agora.isoformat(),
        "fontes": fontes,
        "noticias": da_imprensa,
        "epicos": epicos.para_o_site(),
        "casos": casos.para_o_site(),
        "em_alta": assuntos,
        "executivo": [preparar_executivo(n) for n in noticias if n["source_id"] in EXECUTIVO]
        + [preparar_diario(d) for d in diario],
        "nobel": preparar_nobel(nobel),
        "contas": contas.preparar(siconfi),
        "emendas": emendas.preparar(pix),
        "emendas_mg": emendas_mg.preparar(estaduais),
        "gasto": gasto.preparar(pagamentos),
        "numeros": preparar_numeros(numeros),
        "painel": painel.preparar(do_painel),
        "leis": com_partido_em_bh(escolher_leis(leis), da_camara["vereadores"]),
        "camara": {k: v for k, v in da_camara.items() if k != "vereadores"},
        "vereadores": da_camara["vereadores"],
        "partidos": cores,
        "composicao": composicoes,
        "parlamentos": preparar_parlamentos(das_casas or {}, leis, partidos),
        "eventos": cultura.organizar(cultura.juntar_palacio(agenda, palacio, hoje), hoje),
        "regioes": regioes.catalogo(),
        "previsao": preparar_previsao(previsao, hoje),
        "filmes": cultura.juntar_filmes(
            cultura.preparar_filmes(filmes, hoje),
            {nome: cultura.preparar_filmes(f, hoje) for nome, f in independentes.items()},
        ),
    }


if __name__ == "__main__":
    with banco.conectar() as conn:
        dados = ler(conn)
    if not dados["noticias"]:
        # Melhor o site de ontem no ar que um site vazio.
        sys.exit("Nenhuma notícia no banco: o site não foi refeito.")
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8", newline="\n")
    partes = ("noticias", "leis", "eventos", "filmes")
    print(", ".join(f"{len(dados[p])} {p}" for p in partes), "em", DESTINO)
