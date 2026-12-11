"""Abre uma issue quando um conector falha 2 vezes seguidas; fecha quando ele volta.

Usa o `gh`, já autenticado nos workflows por GH_TOKEN.
"""

import json
import subprocess
import sys

import psycopg

from pipeline import banco

ETIQUETA = "conector-falhando"


def falhando(conn: psycopg.Connection) -> dict[str, str]:
    """Fontes ativas cujas 2 últimas execuções terminaram em erro, com o último erro."""
    linhas = conn.execute(
        """
        select source_id, (array_agg(erro order by inicio desc))[1]
        from (
          select r.source_id, r.status, r.erro, r.inicio,
                 row_number() over (partition by r.source_id order by r.inicio desc) as ordem
          from civico.run r join civico.source s on s.id = r.source_id
          where s.ativo and r.status <> 'rodando'
        ) ultimas
        where ordem <= 2
        group by source_id
        having count(*) = 2 and bool_and(status = 'erro')
        """
    ).fetchall()
    return dict(linhas)


def titulo(fonte: str) -> str:
    return f"Conector {fonte} falhou 2 vezes seguidas"


def gh(*args: str) -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def tentar(*args: str) -> None:
    """Um aviso que falha não impede os outros."""
    try:
        gh(*args)
    except subprocess.CalledProcessError as erro:
        print(f"gh {args[0]} {args[1]} falhou: {erro.stderr}", file=sys.stderr)


def main() -> int:
    with banco.conectar() as conn:
        problemas = falhando(conn)

    tentar("label", "create", ETIQUETA, "--color", "B60205", "--force")
    abertas = json.loads(
        gh("issue", "list", "--label", ETIQUETA, "--state", "open", "--json", "number,title")
    )
    titulos_abertos = {i["title"] for i in abertas}

    for fonte, erro in problemas.items():
        if titulo(fonte) not in titulos_abertos:
            corpo = f"Último erro:\n\n```\n{erro}\n```\n\nFecha sozinha quando a fonte voltar."
            tentar(
                "issue", "create", "--title", titulo(fonte), "--label", ETIQUETA, "--body", corpo
            )
            print(f"Issue aberta: {fonte}")

    ainda_quebradas = {titulo(f) for f in problemas}
    for issue in abertas:
        if issue["title"] not in ainda_quebradas:
            tentar(
                "issue", "close", str(issue["number"]), "--comment", "A fonte voltou a funcionar."
            )
            print(f"Issue fechada: {issue['title']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
