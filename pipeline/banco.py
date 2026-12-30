"""Acesso ao esquema `civico`."""

import os
from datetime import UTC, datetime, timedelta

import psycopg
from psycopg.types.json import Jsonb

from connectors.base import Item, RawItem

PRIMEIRA_COLETA = timedelta(days=7)
SOBREPOSICAO = timedelta(days=2)


def conectar(url: str | None = None) -> psycopg.Connection:
    url = url or os.environ.get("CIVICO_DB_URL")
    if not url:
        raise RuntimeError("Defina CIVICO_DB_URL (ver README).")
    # prepare_threshold=None: o pooler do Supabase não lida bem com prepared statements.
    return psycopg.connect(url, autocommit=True, prepare_threshold=None, connect_timeout=20)


def desde_quando(conn: psycopg.Connection, source_id: str) -> datetime:
    """Última coleta boa, com folga para o que a fonte publica atrasado."""
    ultima = conn.execute(
        "select max(inicio) from civico.run where source_id = %s and status = 'ok'", (source_id,)
    ).fetchone()[0]
    return ultima - SOBREPOSICAO if ultima else datetime.now(UTC) - PRIMEIRA_COLETA


def coletada_ha_pouco(conn: psycopg.Connection, source_id: str, horas: int | None) -> bool:
    if not horas:
        return False
    return conn.execute(
        """select exists (select 1 from civico.run where source_id = %s and status = 'ok'
             and inicio > now() - make_interval(hours => %s))""",
        (source_id, horas),
    ).fetchone()[0]


def iniciar_run(conn: psycopg.Connection, source_id: str) -> int:
    # Execução que ficou "rodando" foi morta no meio (timeout do job): conta como falha.
    conn.execute(
        """update civico.run set status = 'erro', fim = now(), erro = 'Execução interrompida'
           where source_id = %s and status = 'rodando'
             and inicio < now() - interval '30 minutes'""",
        (source_id,),
    )
    return conn.execute(
        "insert into civico.run (source_id) values (%s) returning id", (source_id,)
    ).fetchone()[0]


def finalizar_run(
    conn: psycopg.Connection,
    run_id: int,
    *,
    lidos: int = 0,
    novos: int = 0,
    erro: str | None = None,
) -> None:
    conn.execute(
        """update civico.run
           set fim = now(), status = %s, itens_lidos = %s, itens_novos = %s, erro = %s
           where id = %s""",
        ("erro" if erro else "ok", lidos, novos, erro, run_id),
    )


def eventos_sumidos(
    conn: psycopg.Connection, source_id: str, run_id: int
) -> list[tuple[str, bool]]:
    """Páginas de eventos que ainda não acabaram e que esta execução não viu, e se o site já
    avisa que sumiram. Na frente, os sem aviso que esperam há mais tempo."""
    return conn.execute(
        """
        select i.url, coalesce(i.atualizado_em < boa.inicio, false) as avisado
        from civico.item i
        join civico.run r on r.id = %s
        join lateral (
          select payload from civico.raw_item
          where source_id = i.source_id and url = i.url
          order by coletado_em desc, id desc limit 1
        ) ultimo on true
        cross join (
          select max(inicio) as inicio from civico.run where source_id = %s and status = 'ok'
        ) boa
        where i.source_id = %s and i.tipo = 'evento' and i.atualizado_em < r.inicio
          and ultimo.payload ->> 'fim' >= (now() at time zone 'America/Sao_Paulo')::date::text
        order by avisado, i.atualizado_em, ultimo.payload ->> 'fim'
        """,
        (run_id, source_id, source_id),
    ).fetchall()


def confirmar_evento(conn: psycopg.Connection, source_id: str, url: str) -> None:
    conn.execute(
        "update civico.item set atualizado_em = now() where source_id = %s and url = %s",
        (source_id, url),
    )


def adiar_evento(conn: psycopg.Connection, source_id: str, url: str, run_id: int) -> None:
    """Sem conferir, vale como visto no começo da execução: nem aviso, nem fim da fila."""
    conn.execute(
        """update civico.item set atualizado_em = (select inicio from civico.run where id = %s)
           where source_id = %s and url = %s""",
        (run_id, source_id, url),
    )


def apagar_vencidas(conn: psycopg.Connection, source_id: str, dias: int) -> int:
    """Apaga as notícias antigas de uma fonte que não deixa arquivar."""
    with conn.transaction():
        conn.execute(
            """delete from civico.raw_item where source_id = %s
               and (payload ->> 'publicado_em')::timestamptz
                   <= now() - make_interval(days => %s)""",
            (source_id, dias),
        )
        return conn.execute(
            """delete from civico.item where source_id = %s
               and publicado_em <= now() - make_interval(days => %s)""",
            (source_id, dias),
        ).rowcount


def gravar(conn: psycopg.Connection, raws: list[RawItem], itens: list[Item]) -> int:
    """Grava tudo ou nada. Devolve quantos itens são inéditos."""
    novos = 0
    with conn.transaction():
        for raw in raws:
            conn.execute(
                """insert into civico.raw_item (source_id, url, hash, payload)
                   values (%s, %s, %s, %s) on conflict (hash) do nothing""",
                (raw.source_id, raw.url, raw.hash, Jsonb(raw.payload)),
            )
        for item in itens:
            # xmax = 0 só em linha recém-inserida; item sem mudança não devolve linha.
            linha = conn.execute(
                """
                insert into civico.item as i
                  (hash, tipo, titulo, linha_fina, url, publicado_em, source_id)
                values (%s, %s, %s, %s, %s, %s, %s)
                on conflict (hash) do update set
                  titulo = excluded.titulo,
                  linha_fina = coalesce(excluded.linha_fina, i.linha_fina),
                  atualizado_em = now()
                where i.tipo = 'evento'  -- de evento, interessa quando foi visto pela última vez
                   or i.titulo <> excluded.titulo
                   or i.linha_fina is distinct from coalesce(excluded.linha_fina, i.linha_fina)
                returning xmax = 0
                """,
                (item.hash, item.tipo, item.titulo, item.linha_fina, item.url,
                 item.publicado_em, item.source_id),
            ).fetchone()  # fmt: skip
            novos += bool(linha and linha[0])
    return novos
