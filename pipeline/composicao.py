"""Quem ocupa cada cadeira da Câmara de BH, desde quando, por qual partido e em que bloco.

Junta duas fontes:

- a eleição de 2024 (`docs/eleitos_cmbh_2024.yaml`, gerado por `pipeline.eleitos`): quem se
  elegeu, por qual partido, com quantos votos, e os primeiros suplentes;
- os retratos que `cmbh_vereadores` guarda a cada leitura (desde 26/12/2026): quem está em
  exercício hoje, com partido, bloco e lideranças.

Cada mudança vira um trecho com começo e fim (`mandato`, `filiacao`, `bloco_membro`,
`lideranca`). O Radar só vê a Câmara nos dias em que lê: quando a data exata não vem de uma
fonte, o trecho guarda a data da leitura e a origem `radar` ("já estava em", "já tinha saído
em"). O site mostra a diferença.

A cada coleta, `sincronizar` refaz a Câmara inteira nas tabelas. O site lê das tabelas; sem
elas (antes da migração), monta direto dos retratos.
"""

import sys
import traceback
from collections import defaultdict
from collections.abc import Callable, Hashable
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import psycopg
import yaml
from psycopg.rows import dict_row

from connectors.cmbh_vereadores import CADEIRAS, chave

RAIZ = Path(__file__).resolve().parents[1]
PARTIDOS = RAIZ / "docs" / "partidos.yaml"
ELEITOS = RAIZ / "docs" / "eleitos_cmbh_2024.yaml"
AJUSTES = RAIZ / "docs" / "composicao_ajustes.yaml"
CASA = "cmbh"
POSSE = date(2025, 1, 1)
ELEICAO = "2024-10-06"
MAIORIA = CADEIRAS // 2 + 1
DOIS_TERCOS = -(-CADEIRAS * 2 // 3)
TABELAS = ("mandato", "filiacao", "bloco_membro", "lideranca")


# Partidos --------------------------------------------------------------------------------------


def _forma(sigla: str) -> str:
    """ "PC do B", "PCdoB" e "pcdob" são a mesma sigla; "UNIÃO" e "União" também."""
    return chave(sigla).replace(" ", "")


@dataclass
class Partidos:
    lista: list[dict[str, Any]]
    sem_partido: dict[str, str]

    @classmethod
    def carregar(cls, caminho: Path = PARTIDOS) -> "Partidos":
        dados = yaml.safe_load(caminho.read_text(encoding="utf-8"))
        lista = [{"apelidos": [], **p} for p in dados["partidos"]]
        return cls(lista, dados["sem_partido"])

    def __post_init__(self) -> None:
        self._por_forma = {
            _forma(nome): p["sigla"] for p in self.lista for nome in [p["sigla"], *p["apelidos"]]
        }

    def sigla(self, escrita: str | None) -> str | None:
        """A sigla como o site escreve, ou None se o partido não está em docs/partidos.yaml."""
        return self._por_forma.get(_forma(escrita)) if escrita else None

    def para_o_site(self) -> dict[str, Any]:
        campos = ("sigla", "nome", "numero", "cor", "cor_texto")
        return {
            "lista": [{k: p[k] for k in campos} for p in self.lista],
            "sem_partido": self.sem_partido,
        }


# Eleição ---------------------------------------------------------------------------------------


def carregar_eleitos(caminho: Path = ELEITOS) -> list[dict[str, Any]]:
    return yaml.safe_load(caminho.read_text(encoding="utf-8"))["candidatos"]


def carregar_ajustes(caminho: Path = AJUSTES) -> dict[str, Any]:
    """Os nomes de urna que não batem com o nome parlamentar ("Vile Santos" foi "VILE")."""
    return yaml.safe_load(caminho.read_text(encoding="utf-8")) or {}


_MINUSCULAS = {"da", "das", "de", "do", "dos", "e"}


def nome_proprio(nome_urna: str) -> str:
    """ "CIDA FALABELLA" → "Cida Falabella"; "NENÉM DA FARMÁCIA" → "Neném da Farmácia"."""
    palavras = nome_urna.lower().split()
    return " ".join(
        p if p in _MINUSCULAS and i > 0 else p[:1].upper() + p[1:] for i, p in enumerate(palavras)
    )


def slug(nome: str) -> str:
    return chave(nome).replace(" ", "-")


# Os trechos ------------------------------------------------------------------------------------


def _trechos(valores: list[Hashable | None]) -> list[tuple[Hashable, int, int | None]]:
    """Os valores seguidos iguais, como (valor, primeira leitura, leitura em que mudou ou None)."""
    trechos: list[tuple[Hashable, int, int | None]] = []
    for i, valor in enumerate(valores):
        if trechos and trechos[-1][2] is None and trechos[-1][0] == valor:
            continue
        if trechos and trechos[-1][2] is None:
            trechos[-1] = (trechos[-1][0], trechos[-1][1], i)
        if valor is not None:
            trechos.append((valor, i, None))
    return trechos


def _trecho(datas: list[date], comeco: int, fim: int | None, **campos: Any) -> dict[str, Any]:
    return {
        **campos,
        "inicio": datas[comeco].isoformat(),
        "inicio_origem": "radar",
        "fim": datas[fim].isoformat() if fim is not None else None,
        "fim_origem": "radar" if fim is not None else None,
    }


def montar(
    retratos: list[dict[str, Any]],
    eleitos: list[dict[str, Any]],
    partidos: Partidos,
    ajustes: dict[str, Any] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """`retratos`: os payloads de `cmbh_vereadores`, em qualquer ordem."""
    retratos = sorted(retratos, key=lambda r: r["lido_em"])
    datas = [date.fromisoformat(r["lido_em"]) for r in retratos]
    if not datas:
        return {k: [] for k in ("atores", "mandatos", "filiacoes", "blocos", "liderancas")}
    por_urna = {chave(c["nome_urna"]): c for c in eleitos}
    for parlamentar, urna in (ajustes or {}).get("nomes", {}).items():
        por_urna[chave(parlamentar)] = por_urna[chave(urna)]

    # Cada pessoa uma vez: quem passou pela Câmara desde a primeira leitura, e os eleitos.
    pessoas: dict[str, dict[str, Any]] = {}
    for retrato in retratos:
        for v in retrato["vereadores"]:
            pessoas[slug(v["nome"])] = {"nome": v["nome"], "tse": por_urna.get(chave(v["nome"]))}
    vistos = {id(p["tse"]) for p in pessoas.values() if p["tse"]}
    for c in eleitos:
        if c["situacao"] == "eleito" and id(c) not in vistos:
            nome = nome_proprio(c["nome_urna"])
            pessoas[slug(nome)] = {"nome": nome, "tse": c}

    em: list[dict[str, dict]] = [{slug(v["nome"]): v for v in r["vereadores"]} for r in retratos]
    saida: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for s, pessoa in sorted(pessoas.items()):
        tse = pessoa["tse"]
        eleito = bool(tse and tse["situacao"] == "eleito")
        saida["atores"].append({"slug": s, "nome": pessoa["nome"]})
        dele = [r.get(s) for r in em]

        # Mandato: cada trecho seguido em exercício. O eleito presente na primeira leitura está
        # lá desde a posse; o que já não estava saiu antes dela.
        presenca = _trechos([True if v else None for v in dele])
        if eleito and (not presenca or presenca[0][1] > 0):
            presenca.insert(0, (True, -1, 0))
        for _, comeco, fim in presenca:
            trecho = _trecho(
                datas,
                max(comeco, 0),
                fim,
                slug=s,
                casa=CASA,
                condicao="titular" if eleito else "suplente",
                sq_candidato=tse["sq"] if tse else None,
            )
            if comeco <= 0 and eleito:
                trecho |= {"inicio": POSSE.isoformat(), "inicio_origem": "posse"}
            saida["mandatos"].append(trecho)

        # Partido: o da eleição até a primeira leitura que mostra outro.
        siglas = [partidos.sigla(v["partido"]) if v else None for v in dele]
        for desconhecido in {v["partido"] for v in dele if v and not partidos.sigla(v["partido"])}:
            print(f"Partido fora de docs/partidos.yaml: {desconhecido}", file=sys.stderr)
        filiacoes = [
            _trecho(datas, comeco, fim, slug=s, partido=sigla)
            for sigla, comeco, fim in _trechos(_lembrar(siglas))
        ]
        if tse:
            da_eleicao = {
                "slug": s,
                "partido": tse["partido"],
                "inicio": ELEICAO,
                "inicio_origem": "tse",
                "fim": None,
                "fim_origem": None,
            }
            if filiacoes and filiacoes[0]["partido"] == tse["partido"]:
                filiacoes[0] |= {k: da_eleicao[k] for k in ("inicio", "inicio_origem")}
            else:
                if filiacoes:
                    da_eleicao |= {"fim": filiacoes[0]["inicio"], "fim_origem": "radar"}
                filiacoes.insert(0, da_eleicao)
        saida["filiacoes"] += filiacoes

        # Bloco e lideranças: só o que a Câmara mostra, desde a primeira leitura.
        blocos = [v["bloco"] if v else None for v in dele]
        saida["blocos"] += [
            _trecho(datas, comeco, fim, slug=s, casa=CASA, bloco=b)
            for b, comeco, fim in _trechos(blocos)
        ]
        cargos = sorted({c for v in dele if v for c in v["liderancas"]})
        for cargo in cargos:
            tem = [True if v and cargo in v["liderancas"] else None for v in dele]
            saida["liderancas"] += [
                _trecho(datas, comeco, fim, slug=s, casa=CASA, tipo=cargo)
                for _, comeco, fim in _trechos(tem)
            ]
    return dict(saida)


def _lembrar(valores: list[str | None]) -> list[str | None]:
    """O partido de quem saiu da Câmara continua o último que se viu: sair não é se desfiliar."""
    vistos: list[str | None] = []
    for v in valores:
        vistos.append(v if v is not None else (vistos[-1] if vistos else None))
    return vistos


# Banco -----------------------------------------------------------------------------------------


def retratos(conn: psycopg.Connection) -> list[dict[str, Any]]:
    """Um retrato por dia de leitura: se a Câmara foi lida duas vezes no dia, vale a última."""
    linhas = conn.execute(
        """
        select distinct on (payload ->> 'lido_em') payload from civico.raw_item
        where source_id = 'cmbh_vereadores'
        order by payload ->> 'lido_em', coletado_em desc, id desc
        """
    ).fetchall()
    return [linha[0] for linha in linhas]


def gravar(conn: psycopg.Connection, montado: dict[str, list], partidos: Partidos) -> None:
    """Refaz a Câmara de BH inteira, tudo ou nada."""
    with conn.transaction():
        for p in partidos.lista:
            conn.execute(
                """
                insert into civico.partido (sigla, nome, numero, cor, cor_texto, apelidos)
                values (%s, %s, %s, %s, %s, %s)
                on conflict (sigla) do update set
                  nome = excluded.nome, numero = excluded.numero, cor = excluded.cor,
                  cor_texto = excluded.cor_texto, apelidos = excluded.apelidos
                """,
                (p["sigla"], p["nome"], p["numero"], p["cor"], p["cor_texto"], p["apelidos"]),
            )
        ids = {}
        for a in montado["atores"]:
            ids[a["slug"]] = conn.execute(
                """
                insert into civico.ator (slug, nome, tipo) values (%s, %s, 'pessoa')
                on conflict (slug) do update set nome = excluded.nome
                returning id
                """,
                (a["slug"], a["nome"]),
            ).fetchone()[0]
        todos = list(ids.values())
        for tabela in ("mandato", "bloco_membro", "lideranca"):
            conn.execute(f"delete from civico.{tabela} where casa = %s", (CASA,))
        conn.execute("delete from civico.filiacao where ator_id = any(%s)", (todos,))
        colunas = {
            "mandato": ("mandatos", ["casa", "condicao", "sq_candidato"]),
            "filiacao": ("filiacoes", ["partido"]),
            "bloco_membro": ("blocos", ["casa", "bloco"]),
            "lideranca": ("liderancas", ["casa", "tipo"]),
        }
        datas = ["inicio", "inicio_origem", "fim", "fim_origem"]
        for tabela, (chave_, proprias) in colunas.items():
            nomes = ["ator_id", *proprias, *datas]
            sql = (
                f"insert into civico.{tabela} ({', '.join(nomes)}) "
                f"values ({', '.join(['%s'] * len(nomes))})"
            )
            for linha in montado.get(chave_, []):
                conn.execute(sql, [ids[linha["slug"]], *(linha[c] for c in proprias + datas)])


def ler(conn: psycopg.Connection) -> tuple[dict[str, list], Partidos]:
    """O mesmo que `montar` devolve, lido das tabelas, e os partidos da tabela."""
    with conn.cursor(row_factory=dict_row) as cur:
        lista = cur.execute(
            "select sigla, nome, numero, cor, cor_texto, apelidos from civico.partido"
            " order by numero"
        ).fetchall()
        montado: dict[str, list] = {
            "atores": cur.execute(
                """
                select distinct a.slug, a.nome from civico.ator a
                join civico.mandato m on m.ator_id = a.id and m.casa = %s
                order by a.slug
                """,
                (CASA,),
            ).fetchall()
        }
        colunas = {
            "mandato": ("mandatos", "casa, condicao, sq_candidato", "t.casa = %(casa)s"),
            "filiacao": ("filiacoes", "partido", "m.id is not null"),
            "bloco_membro": ("blocos", "casa, bloco", "t.casa = %(casa)s"),
            "lideranca": ("liderancas", "casa, tipo", "t.casa = %(casa)s"),
        }
        for tabela, (nome, proprias, filtro) in colunas.items():
            proprias_t = ", ".join(f"t.{c.strip()}" for c in proprias.split(","))
            linhas = cur.execute(
                f"""
                select a.slug, {proprias_t}, t.inicio, t.inicio_origem, t.fim, t.fim_origem
                from civico.{tabela} t join civico.ator a on a.id = t.ator_id
                left join lateral (
                  select id from civico.mandato where ator_id = a.id and casa = %(casa)s limit 1
                ) m on true
                where {filtro}
                order by a.slug, t.inicio, t.id
                """,
                {"casa": CASA},
            ).fetchall()
            for linha in linhas:
                for campo in ("inicio", "fim"):
                    if linha[campo] is not None:
                        linha[campo] = linha[campo].isoformat()
            montado[nome] = linhas
    return montado, Partidos([dict(p) for p in lista], Partidos.carregar().sem_partido)


def sincronizar(conn: psycopg.Connection) -> None:
    """Chamado ao fim de cada coleta. Se der errado, a coleta segue e o site usa a última."""
    try:
        partidos = Partidos.carregar()
        montado = montar(retratos(conn), carregar_eleitos(), partidos, carregar_ajustes())
        if montado["atores"]:
            gravar(conn, montado, partidos)
    except Exception:
        print("Composição da Câmara: não foi gravada", file=sys.stderr)
        traceback.print_exc()


# Para o site -----------------------------------------------------------------------------------


def _vigente(trechos: list[dict], **filtro: Any) -> list[dict]:
    return [t for t in trechos if t["fim"] is None and all(t[k] == v for k, v in filtro.items())]


def para_o_site(montado: dict[str, list], eleitos: list[dict[str, Any]]) -> dict[str, Any]:
    """O que o hemiciclo e o cartão de cada vereador precisam, por slug."""
    tse = {c["sq"]: c for c in eleitos}
    nomes = {a["slug"]: a["nome"] for a in montado["atores"]}
    filiacoes: dict[str, list[dict]] = defaultdict(list)
    for f in montado["filiacoes"]:
        filiacoes[f["slug"]].append(f)
    em_exercicio: dict[str, dict[str, Any]] = {}
    saidas = []
    for m in montado["mandatos"]:
        candidato = tse.get(m["sq_candidato"]) if m["sq_candidato"] else None
        dele = filiacoes[m["slug"]]
        atual = next((f["partido"] for f in reversed(dele) if f["fim"] is None), None)
        da_eleicao = next((f["partido"] for f in dele if f["inicio_origem"] == "tse"), None)
        sobre = {
            "condicao": m["condicao"],
            "partido_eleicao": da_eleicao,
            "mudou_de_partido": bool(da_eleicao and atual and da_eleicao != atual),
            "votos_2024": candidato["votos"] if candidato else None,
            "genero": candidato["genero"] if candidato else None,
        }
        if m["fim"] is None:
            em_exercicio[m["slug"]] = {
                **sobre,
                "desde": m["inicio"],
                "desde_origem": m["inicio_origem"],
            }
        else:
            saidas.append(
                {
                    "id": m["slug"],
                    "nome": nomes[m["slug"]],
                    "partido": atual,
                    **sobre,
                    "ate": m["fim"],
                    "ate_origem": m["fim_origem"],
                }
            )
    return {
        "cadeiras": CADEIRAS,
        "maioria": MAIORIA,
        "dois_tercos": DOIS_TERCOS,
        "em_exercicio": em_exercicio,
        "saidas": sorted(saidas, key=lambda s: s["ate"], reverse=True),
    }


def com_dados_da_eleicao(
    vereadores: list[dict], composicao: dict[str, Any], sigla: Callable[[str | None], str | None]
) -> list[dict]:
    """Os vereadores do site com a sigla do site e o que a eleição e o histórico contam."""
    vazio = {
        "condicao": None,
        "partido_eleicao": None,
        "mudou_de_partido": False,
        "votos_2024": None,
        "genero": None,
        "desde": None,
        "desde_origem": None,
    }
    return [
        {
            **v,
            "partido": sigla(v["partido"]) or v["partido"],
            **vazio,
            **composicao["em_exercicio"].get(v["id"], {}),
        }
        for v in vereadores
    ]
