"""Tira do banco, durante o backup, as notícias das fontes que não deixam arquivar.

São as que têm `prazo_dias` no catálogo. O backup fica guardado por 90 dias num repositório
público, onde qualquer pessoa pode baixá-lo. Antes da cópia, `guardar` as passa para um arquivo
do próprio computador da rotina; depois, `devolver` as põe de volta:

    uv run python -m pipeline.efemeras guardar efemeras.json
    uv run python -m pipeline.efemeras devolver efemeras.json
"""

import json
import sys
from pathlib import Path

import psycopg
from psycopg import sql

from pipeline import banco, fontes

TABELAS = ("raw_item", "item")


def guardar(conn: psycopg.Connection, arquivo: Path, ids: list[str]) -> int:
    """Só apaga de vez depois de o arquivo estar escrito."""
    with conn.transaction():
        linhas = {
            t: [
                linha
                for (linha,) in conn.execute(
                    sql.SQL(
                        "delete from civico.{0} where source_id = any(%s) returning to_jsonb({0})"
                    ).format(sql.Identifier(t)),
                    (ids,),
                )
            ]
            for t in TABELAS
        }
        arquivo.write_text(json.dumps(linhas, ensure_ascii=False), encoding="utf-8")
    return len(linhas["item"])


def devolver(conn: psycopg.Connection, arquivo: Path) -> int:
    """Pode rodar de novo: o que já voltou, ou foi lido outra vez nesse meio-tempo, fica."""
    if not arquivo.exists():
        return 0
    linhas = json.loads(arquivo.read_text(encoding="utf-8"))
    with conn.transaction():
        for t in TABELAS:
            for linha in linhas[t]:
                conn.execute(
                    sql.SQL(
                        "insert into civico.{0} overriding system value"
                        " select * from jsonb_populate_record(null::civico.{0}, %s::jsonb)"
                        " on conflict do nothing"
                    ).format(sql.Identifier(t)),
                    (json.dumps(linha),),
                )
    return len(linhas["item"])


if __name__ == "__main__":
    acao, caminho = sys.argv[1], Path(sys.argv[2])
    with banco.conectar() as conn:
        if acao == "guardar":
            efemeras = [f.id for f in fontes.carregar() if f.prazo_dias]
            print(guardar(conn, caminho, efemeras), "notícias fora da cópia")
        elif acao == "devolver":
            print(devolver(conn, caminho), "notícias de volta")
        else:
            sys.exit("Use guardar ou devolver.")
