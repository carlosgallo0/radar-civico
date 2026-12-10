"""Escreve docs/status.md com o resumo das últimas 24 horas."""

from datetime import UTC, datetime
from pathlib import Path

import psycopg

from pipeline import banco

DESTINO = Path(__file__).parent.parent / "docs" / "status.md"


def gerar(conn: psycopg.Connection, agora: datetime) -> str:
    linhas = conn.execute(
        """
        select s.id,
               count(r.id) filter (where r.status = 'ok'),
               count(r.id) filter (where r.status = 'erro'),
               coalesce(sum(r.itens_novos), 0),
               (select max(fim) from civico.run where source_id = s.id and status = 'ok')
        from civico.source s
        left join civico.run r on r.source_id = s.id and r.inicio > now() - interval '24 hours'
        where s.ativo
        group by s.id
        order by s.id
        """
    ).fetchall()
    total = conn.execute("select count(*) from civico.item").fetchone()[0]
    tamanho = conn.execute(
        "select pg_size_pretty(pg_database_size(current_database()))"
    ).fetchone()[0]

    texto = [
        "# Status da coleta",
        "",
        f"Atualizado em {agora:%d/%m/%Y %H:%M} UTC. Itens no banco: {total}. "
        f"Tamanho do banco (todos os projetos): {tamanho} de 500 MB.",
        "",
        "Últimas 24 horas:",
        "",
        "| Fonte | Execuções ok | Com erro | Itens novos | Última coleta boa (UTC) |",
        "|---|---:|---:|---:|---|",
    ]
    for fonte, ok, erro, novos, ultima in linhas:
        quando = f"{ultima.astimezone(UTC):%d/%m %H:%M}" if ultima else "nunca"
        texto.append(f"| {fonte} | {ok} | {erro} | {novos} | {quando} |")
    return "\n".join(texto) + "\n"


if __name__ == "__main__":
    with banco.conectar() as conn:
        DESTINO.write_text(gerar(conn, datetime.now(UTC)), encoding="utf-8", newline="\n")
