"""Em alta: os assuntos mais citados nas notícias, sem IA e sem custo.

Conta em quantas notícias aparece cada palavra ou expressão curta ("greve de ônibus"), no título
ou na linha fina, que é tudo o que o radar guarda dos veículos. Uma notícia conta uma vez, por
mais que repita a palavra. Três janelas (24 horas, 7 dias e 60 dias), cada uma por instância e
comparada com a janela anterior, do mesmo tamanho.

Cada assunto leva a lista das notícias em que foi contado (a posição delas na lista recebida),
de qualquer data, para o site filtrar exatamente essas, no período que a pessoa escolher.

Crimes, acidentes e famosos ficam de fora: o nome de quem não é figura pública não pode
virar assunto em alta (LGPD).
"""

import re
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

# id → (horas, quantas casas tem o mapa de calor de cada assunto)
JANELAS = {"24h": (24, 12), "7d": (168, 7), "60d": (1440, 10)}
LUGARES = ("bh", "mg", "br", "mundo")
EIXOS = ("politica", "economia", "cultura")
FORA = {"ocorrencias", "famosos"}
# Os termos destas não permitem mineração de dados: não entram na contagem nem na comparação de
# títulos. Chegam aos assuntos por pipeline/etiquetas.py (docs/decisoes/0017-new-york-times.md).
FONTES_FORA = {"nytimes"}
QUANTOS = 24
MINIMO = 2
# Na semana, os assuntos de cada faixa contados só nas notícias dela: a gaveta "O que está
# rolando" mostra cinco, e a lista geral, puxada por Economia e Política, quase não tem os
# de Cultura.
POR_EIXO = 8
# Com um épico escolhido, o Em alta mostra os assuntos dele: uma lista menor, para a página não
# crescer demais (são cinco listas a mais em cada janela e lugar).
POR_EPICO = 12
# Para entrar na lista, um nome próprio ("Diego Sanches", "Vale") vale por uma vez e meia: senão
# palavras comuns ("bairro", "obras") tomam as vagas de quem é, de fato, o assunto.
PESO_DO_NOME = 1.5

# Nunca são assunto, nem dentro de uma expressão.
PARADAS = set(
    """
    a à às ao aos o os um uma uns umas de da do das dos dum duma em na no nas nos num numa
    por pela pelo pelas pelos para pra com sem sob sobre entre até após ante contra desde
    perante trás e ou mas nem que se como quando onde quem qual quais cujo cuja porque pois
    já ainda também só mais menos muito muita muitos muitas pouco pouca tão tanto bem mal
    não sim nunca sempre agora hoje ontem amanhã aqui ali lá então assim depois antes enquanto
    eu tu ele ela nós vós eles elas você vocês me te lhe nos vos lhes seu sua seus suas
    meu minha meus minhas nosso nossa nossos nossas este esta estes estas esse essa esses
    essas aquele aquela aqueles aquelas isto isso aquilo outro outra outros outras todo toda
    todos todas cada qualquer algum alguma alguns algumas nenhum nenhuma mesmo mesma tal
    ser é são era eram foi foram será serão seria sido sendo seja sejam estar está estão
    estava estavam esteve estará ter tem têm tinha tinham teve terá terão tido ter haver há
    houve haverá vai vão ir pode podem poderá deve devem deverá fazer faz fazem fez feito
    fica ficam ficou diz dizem disse afirma afirmou segundo conforme cerca quase
    nesta neste nessa nesse nestas nestes desta deste dessa desse daquele naquele
    segunda-feira terça-feira quarta-feira quinta-feira sexta-feira sábado domingo
    segunda terça quarta quinta sexta dia dias semana semanas mês meses ano anos hora horas
    janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro
    um dois duas três quatro cinco seis sete oito nove dez primeiro primeira segundo
    veja saiba entenda leia confira assista vídeo vídeos foto fotos post assunto notícias
    notícia relacionadas reportagem edição matéria leia-se
    the a an of to in on at for from by with and or but is are was were be been has have
    had will would can could that this these those it its as not no new says said over after
    """.split()
)

# Comuns demais para serem assunto sozinhas, mas entram em expressão: "ajuste fiscal".
GENERICAS = set(
    """
    governo projeto projetos proposta presidente estado estados estadual federal municipal
    nacional central público pública públicos públicas social cidade cidades país capital
    região grande novo nova novos novas maior menor milhões bilhões mil reais setor grupo
    empresa empresas pessoas homem mulher ministério ministro deputado deputados deputada
    vereador vereadores senador prefeito prefeitura câmara senado assembleia texto votação
    plenário comissão lei leis decisão programa serviço serviços parte caso ação ações
    medida medidas pedido alta queda aumento redução recebe aprova aprovou aprovado
    aprovada prevê marca chega abre volta defende reúne aponta mostra muda anuncia
    brasil brasileiro brasileira brasileiros brasileiras minas gerais mineiro mineira
    belo horizonte bh mg br paulo rio janeiro tempo meio final futuro vida trabalho
    instituto departamento secretaria órgão casa centro norte sul leste oeste ordem
    tema fim início durante destaque resultado avanço especial diferentes data noite
    manhã tarde atividade atividades profissional profissionais cultural culturais geral
    forma modo tipo vez vezes número total valor parte partes lado nível série etapa fase
    nome nomes história ponto pontos questão situação momento processo sistema área áreas
    local locais nacionais internacional internacionais mundial regional estaduais
    federais municipais oficial oficiais principal principais primeiro último última
    nova novas grande grandes pequeno pequena alto alta baixo baixa bom boa melhor pior
    importante possível necessário maior maiores menores mesmo própria próprio
    partir ampliar garantir realizar receber promover celebrar lançar criar fazer levar
    reúne promove ganha recebeu realizada realizado realizadas realizados apresentado
    apresenta apresentou celebra lança lançou assina assinou suspende suspendeu reforça
    segue trata tratar cria criou leva levou amplia ampliou garante garantiu inicia
    iniciou começa começou termina encerra encerrou divulga divulgou confirma confirmou
    pede pediu quer busca vira virou passa passou tem dá deu sai saiu entra entrou anuncia
    anunciou destaca destacou explica explicou registra registrou alerta alertou cobra
    cobrou critica criticou nega negou rebate defendeu aponta apontou mostra mostrou
    sobe subiu cai caiu recua recuou avança avançou cresce cresceu atinge atingiu soma
    somam ganham recebem participam participa conta contam vence venceu perde perdeu
    oferece oferecem libera liberou afeta afetados assume assumir votar votou conquista
    importante importantes definitivo definitiva política justiça união corte prêmio
    balanço recorde qualidade execução avaliação mudança mudanças combate defesa produção
    show rua moradores pesquisa acordo contrato pagamento plano planos dado civil gestão
    unidade participação coloca colocou precisa precisam relatório fortalece reunião
    reuniões rede apenas bate
    president government state national people year years week first last more most
    """.split()
)
# Substantivos que parecem verbo ou particípio pela terminação.
NAO_SAO_VERBOS = set(
    """
    militar militares escolar escolares familiar popular populares lugar lugares mar bar
    celular dólar dólares açúcar mulher mulheres colher poder poderes prazer lazer
    dados deputados estados aliados advogados partidos pedidos mercados resultados feriados
    soldados eleitos convidados candidatos sindicatos mandados
    """.split()
)
_VERBAL = re.compile(r"\w{3,}(?:ar|er|ir|am|ados|adas|idos|idas)")


def generica(chave: str) -> bool:
    """Comum demais para ser assunto sozinha: as da lista, verbos ("ampliar", "aproximam") e
    particípios ("afetados")."""
    return chave in GENERICAS or (chave not in NAO_SAO_VERBOS and bool(_VERBAL.fullmatch(chave)))


# Ligam duas palavras numa expressão só: "greve de ônibus", "Lula da Silva".
LIGAS = {"de", "da", "do", "das", "dos"}

# Sobras dos feeds que não são texto da notícia.
_RUIDO = re.compile(
    r"The post .*? appeared first on .*?\.|Foto:\s*[^/]{0,60}/\s*\S+|Assunto:\s*|\(\d[\d/]*\)",
    re.IGNORECASE,
)
_FRASES = re.compile(r"[^\w\s'-]+|\s[-–—]\s")
_PALAVRA = re.compile(r"\w+(?:[-']\w+)*")


@dataclass
class Palavra:
    chave: str
    forma: str
    # A primeira de uma frase vem com maiúscula de qualquer jeito: não diz se é nome próprio.
    abre: bool


def palavras(texto: str) -> list[list[Palavra]]:
    """As palavras de cada frase. Pontuação separa: "ônibus, greve" não vira expressão."""
    texto = unicodedata.normalize("NFC", _RUIDO.sub(" ", texto or ""))
    frases = []
    for frase in _FRASES.split(texto):
        achadas = _PALAVRA.findall(frase)
        frases.append([Palavra(p.lower(), p, i == 0) for i, p in enumerate(achadas)])
    return [f for f in frases if f]


def conta(p: Palavra) -> bool:
    """Pode fazer parte de um assunto: nem vazia, nem número, nem curta (fora siglas como STF)."""
    if p.chave in PARADAS or not any(c.isalpha() for c in p.chave):
        return False
    return len(p.chave) >= 3 or (len(p.chave) == 2 and p.forma.isupper())


def singular(chaves: Iterable[str]) -> dict[str, str]:
    """ "obras" conta como "obra" e "eleições" como "eleição", se a outra forma também aparece."""
    todas = set(chaves)
    regras = (("ões", "ão"), ("ães", "ão"), ("ais", "al"), ("eis", "el"), ("s", ""))
    troca = {}
    for chave in todas:
        for fim, novo in regras:
            if chave.endswith(fim) and (base := chave[: -len(fim)] + novo) in todas:
                troca[chave] = base
                break
    return troca


@dataclass
class Noticia:
    indice: int
    ms: float
    lugar: str
    eixo: str
    epicos: frozenset[str] = frozenset()
    no_titulo: set[str] = field(default_factory=set)
    no_texto: set[str] = field(default_factory=set)


def expressoes(frases: list[list[Palavra]], troca: dict[str, str]) -> Iterable[tuple]:
    """Cada assunto da frase: palavras soltas, pares vizinhos e trios ligados por "de"."""
    for frase in frases:
        chaves = [troca.get(p.chave, p.chave) for p in frase]
        boas = [conta(p) for p in frase]
        for i, p in enumerate(frase):
            if not boas[i]:
                continue
            yield (chaves[i],), (p,)
            if i + 1 < len(frase) and boas[i + 1]:
                yield (chaves[i], chaves[i + 1]), (p, frase[i + 1])
            if i + 2 < len(frase) and chaves[i + 1] in LIGAS and boas[i + 2]:
                yield (chaves[i], chaves[i + 1], chaves[i + 2]), (p, frase[i + 1], frase[i + 2])


def vale(termo: tuple[str, ...], genericas: set[str]) -> bool:
    """Sozinha, uma palavra genérica não é assunto; numa expressão, precisa de outra que seja."""
    return any(c not in genericas and not generica(c) and c not in LIGAS for c in termo)


def escrever(formas: Counter) -> str:
    """Como o assunto aparece mais nos textos, preferindo o meio da frase, onde a maiúscula diz
    se é nome próprio: "Lula", "ajuste fiscal"."""
    meio = Counter({f: n for (f, abre), n in formas.items() if not abre})
    if meio:
        return meio.most_common(1)[0][0]
    # Só no começo de frase: a primeira palavra fica em minúscula, menos as siglas.
    primeira, *resto = formas.most_common(1)[0][0][0].split(" ")
    return " ".join([primeira if primeira.isupper() else primeira.lower(), *resto])


def ler(noticias: list[dict[str, Any]]) -> tuple[list[Noticia], dict[tuple, Counter]]:
    textos = [
        (i, n, palavras(n["titulo"]), palavras(n.get("linha_fina") or ""))
        for i, n in enumerate(noticias)
        if n.get("tema") not in FORA and n.get("fonte") not in FONTES_FORA
    ]
    troca = singular(p.chave for _, _, *partes in textos for f in partes for fr in f for p in fr)
    genericas = GENERICAS | {troca.get(g, g) for g in GENERICAS}
    formas: dict[tuple, Counter] = defaultdict(Counter)
    lidas = []
    for i, n, titulo, linha_fina in textos:
        lida = Noticia(
            i,
            datetime.fromisoformat(n["data"]).timestamp(),
            n["lugar"],
            n["eixo"],
            frozenset(e["epico"] for e in n.get("epicos") or []),
        )
        for parte, onde in ((titulo, lida.no_titulo), (linha_fina, lida.no_texto)):
            for termo, ps in expressoes(parte, troca):
                if vale(termo, genericas):
                    onde.add(termo)
                    formas[termo][(" ".join(p.forma for p in ps), ps[0].abre)] += 1
        lidas.append(lida)
    # "baixo ruído" e "públicos gratuitos" não são assunto; "Banco Central", com maiúscula, é.
    fracas = {
        t
        for t, f in formas.items()
        if len(t) > 1
        and any(
            forma.islower() and (t[i] in genericas or generica(t[i]))
            for i, forma in ((0, escrever(f).split()[0]), (-1, escrever(f).split()[-1]))
        )
    }
    for lida in lidas:
        lida.no_titulo -= fracas
        lida.no_texto -= fracas
    return lidas, {t: f for t, f in formas.items() if t not in fracas}


def escolher(
    docs: dict[tuple, set[int]],
    titulos: dict[tuple, set[int]],
    nomes: set[str] = frozenset(),
    quantos: int = QUANTOS,
) -> list[tuple]:
    """Os assuntos mais citados, sem repetir o mesmo assunto com outras palavras.

    - Precisa estar em ao menos um título: a linha fina conta, mas sozinha traz muito ruído.
    - Uma palavra some quando uma expressão que a contém cobre a maior parte das notícias dela:
      "greve" some atrás de "greve de ônibus"; "ônibus", que aparece em outras, fica.
    - Uma expressão some quando nada acrescenta a um assunto já escolhido: "Lula da Silva"
      atrás de "Lula", porque "Silva" só aparece junto com ele. Vale só para nomes próprios
      (`nomes`): "greve de ônibus" é um assunto dentro de "ônibus", não outro nome para ele.
    - Na disputa pelas vagas, nome próprio pesa `PESO_DO_NOME`; a lista sai na ordem das contagens.
    """

    def peso(t: tuple) -> float:
        nome = all(c in nomes for c in set(t) - LIGAS)
        return len(docs[t]) * (PESO_DO_NOME if nome else 1)

    def contagem(t: tuple) -> tuple:
        return (-len(docs[t]), -len(titulos[t]), t)

    ordem = sorted(
        (t for t, d in docs.items() if len(d) >= MINIMO and titulos.get(t)),
        key=lambda t: (-peso(t), *contagem(t)),
    )
    maiores = defaultdict(list)
    for t in ordem:
        if len(t) > 1:
            for c in set(t) - LIGAS:
                maiores[c].append(t)

    def coberta(t: tuple) -> bool:
        return len(t) == 1 and any(len(docs[m]) >= 0.6 * len(docs[t]) for m in maiores[t[0]])

    def repete(t: tuple, outro: tuple) -> bool:
        if len(docs[t] & docs[outro]) < 0.75 * len(docs[t]):
            return False
        a_mais = set(t) - set(outro) - LIGAS
        if any(c not in nomes for c in a_mais if (c,) in docs):
            return False
        # O nome a mais precisa ter vida própria fora do assunto já escolhido.
        return all(
            len(docs[(c,)] & docs[outro]) >= 0.8 * len(docs[(c,)]) for c in a_mais if (c,) in docs
        )

    escolhidos: list[tuple] = []
    for t in ordem:
        if coberta(t):
            continue
        igual = next((i for i, e in enumerate(escolhidos) if repete(t, e)), None)
        if igual is None:
            escolhidos.append(t)
        elif set(escolhidos[igual]) < set(t) and len(docs[t]) >= 0.75 * len(
            docs[escolhidos[igual]]
        ):
            # Quase as mesmas notícias, mais preciso: "Flávio Bolsonaro" no lugar de "Bolsonaro".
            escolhidos[igual] = t
        if len(escolhidos) == quantos:
            break
    return sorted(escolhidos, key=contagem)


def em_alta(noticias: list[dict[str, Any]], agora: datetime) -> dict[str, Any]:
    """Para cada janela e cada instância: quantas notícias e os assuntos mais citados."""
    lidas, formas = ler(noticias)
    nomes = {t[0] for t, f in formas.items() if len(t) == 1 and escrever(f)[0].isupper()}
    fim = agora.timestamp()
    mais_antiga = min((n.ms for n in lidas), default=fim)
    resultado: dict[str, Any] = {}
    for janela, (horas, casas) in JANELAS.items():
        largura = timedelta(hours=horas).total_seconds()
        inicio, antes = fim - largura, fim - 2 * largura
        # Sem notícias guardadas da janela anterior inteira, não dá para dizer o que cresceu.
        compara = mais_antiga <= antes
        resultado[janela] = {}
        for lugar in LUGARES:
            daqui = [n for n in lidas if n.lugar == lugar]
            agora_ = [n for n in daqui if inicio < n.ms <= fim]
            docs: dict[tuple, set[int]] = defaultdict(set)
            titulos: dict[tuple, set[int]] = defaultdict(set)
            for i, n in enumerate(agora_):
                for termo in n.no_titulo | n.no_texto:
                    docs[termo].add(i)
                for termo in n.no_titulo:
                    titulos[termo].add(i)

            r = Recorte(agora_, daqui, inicio, antes, largura, casas, compara, formas)
            resultado[janela][lugar] = {
                "total": len(agora_),
                "termos": [descrever(r, t, docs, titulos) for t in escolher(docs, titulos, nomes)],
                "epicos": por_epico(r, docs, titulos, nomes),
            }
            if janela == "7d":
                resultado[janela][lugar]["eixos"] = {
                    eixo: por_eixo(eixo, agora_, docs, titulos, formas, nomes) for eixo in EIXOS
                }
    return resultado


@dataclass
class Recorte:
    """Uma janela num lugar: as notícias dela e as de qualquer data, e como medir o tempo."""

    agora: list[Noticia]
    daqui: list[Noticia]
    inicio: float
    antes: float
    largura: float
    casas: int
    compara: bool
    formas: dict[tuple, Counter]


def descrever(
    r: Recorte,
    t: tuple,
    docs: dict[tuple, set[int]],
    titulos: dict[tuple, set[int]],
    epico: str = "",
) -> dict[str, Any]:
    """Um assunto: contagem, linha das faixas, mapa de calor e as notícias em que foi contado.

    Com `epico`, tudo vale só para as notícias do épico.
    """

    def tem(n: Noticia) -> bool:
        return (not epico or epico in n.epicos) and (t in n.no_titulo or t in n.no_texto)

    calor = [0] * r.casas
    eixos = dict.fromkeys(EIXOS, 0)
    for i in docs[t]:
        n = r.agora[i]
        calor[min(r.casas - 1, int((n.ms - r.inicio) / r.largura * r.casas))] += 1
        eixos[n.eixo] = eixos.get(n.eixo, 0) + 1
    return {
        "termo": escrever(r.formas[t]),
        "n": len(docs[t]),
        "titulo": len(titulos[t]),
        "antes": sum(r.antes < n.ms <= r.inicio and tem(n) for n in r.daqui) if r.compara else None,
        "eixos": [eixos[e] for e in EIXOS],
        "calor": calor,
        "noticias": sorted(n.indice for n in r.daqui if tem(n)),
    }


def por_epico(
    r: Recorte,
    docs: dict[tuple, set[int]],
    titulos: dict[tuple, set[int]],
    nomes: set[str],
) -> dict[str, list[dict[str, Any]]]:
    """Os assuntos mais citados nas notícias de cada épico, para o Em alta seguir o chapéu.

    Contagem, mapa de calor, janela anterior e lista de notícias: só as do épico.
    """
    resultado = {}
    for epico in sorted({e for n in r.daqui for e in n.epicos}):
        do_epico = {i for i, n in enumerate(r.agora) if epico in n.epicos}
        docs_ = {t: d & do_epico for t, d in docs.items() if d & do_epico}
        titulos_ = {t: d & do_epico for t, d in titulos.items() if d & do_epico}
        resultado[epico] = [
            descrever(r, t, docs_, titulos_, epico)
            for t in escolher(docs_, titulos_, nomes, quantos=POR_EPICO)
        ]
    return resultado


def por_eixo(
    eixo: str,
    noticias: list[Noticia],
    docs: dict[tuple, set[int]],
    titulos: dict[tuple, set[int]],
    formas: dict[tuple, Counter],
    nomes: set[str],
) -> list[dict[str, Any]]:
    """Os assuntos mais citados só nas notícias de uma faixa, com as notícias em que aparecem."""
    da_faixa = {i for i, n in enumerate(noticias) if n.eixo == eixo}
    docs_ = {t: d & da_faixa for t, d in docs.items() if d & da_faixa}
    titulos_ = {t: d & da_faixa for t, d in titulos.items() if d & da_faixa}
    return [
        {
            "termo": escrever(formas[t]),
            "noticias": sorted(noticias[i].indice for i in docs_[t]),
        }
        for t in escolher(docs_, titulos_, nomes, quantos=POR_EIXO)
    ]
