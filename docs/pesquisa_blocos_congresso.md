# Blocos de poder no Congresso: como separar

Pesquisa de 31/12/2026, sem código. O pedido do dono do projeto foi entender como mostrar os blocos que mandam de fato na Câmara dos Deputados e no Senado. No plano federal, esses blocos têm menos a ver com estado e mais com as alianças feitas a cada projeto. A implementação vem depois, a partir daqui.

## Resumo

- **Os blocos formais não respondem à pergunta.** Na Câmara, servem para dividir as vagas da Mesa e das comissões. Um mesmo bloco pode ter partido da base e partido da oposição. Hoje são 7 na Câmara (legislatura 57) e 5 no Senado.
- **O que separa de fato é governo × oposição.** Essa divisão aparece nas votações nominais, e a pesquisa sobre o Congresso a trata como um eixo próprio, diferente de esquerda e direita (Zucco, 2009; Zucco e Lauderdale, 2011). Figueiredo e Limongi (1999) mostram que a coalizão do governo explica a maior parte dos votos no plenário.
- **As duas casas publicam o necessário em dados abertos:** o voto de cada parlamentar em cada votação nominal e a orientação de cada bancada, inclusive a do **Governo**.
- **Recomendação:**
  1. Começar pela **concordância com a orientação do governo** de cada parlamentar, que é a medida do Basômetro do Estadão e do Radar do Congresso, do Congresso em Foco. Ela vira um agrupamento novo do hemiciclo: base, meio e oposição.
  2. Depois, para revelar grupos que a orientação não mostra, uma **matriz de concordância entre pares** (quem vota junto de quem), resumida num eixo.
- **O momento é bom.** Em 5/1/2027 toma posse o governo eleito em 2026 (a data mudou com a Emenda Constitucional 111) e em 1º/2/2027 começa a legislatura nova. A conta começa do zero com as duas, sem misturar governos.

## O que cada casa publica

Conferido em 31/12/2026, com poucos acessos.

| | Câmara dos Deputados | Senado |
|---|---|---|
| Voto de cada um | `GET /api/v2/votacoes/{id}/votos`, ou o arquivo do ano `arquivos/votacoesVotos/csv/votacoesVotos-{ano}.csv` (id, nome, partido e UF do deputado, voto) | `GET /dadosabertos/votacao?dataInicio=…&dataFim=…`: todas as votações do período, com `votos` (código, nome, partido, UF, sexo, voto) |
| Orientação das bancadas | `GET /votacoes/{id}/orientacoes`, ou `votacoesOrientacoes-{ano}.csv`; a coluna `siglaBancada` traz partidos, federações, `Governo`, `Maioria`, `Minoria` e `Oposição` | `GET /dadosabertos/plenario/votacao/orientacaoBancada/{inicio}/{fim}`: `orientacoesLideranca` com partido e voto, inclusive `Governo` |
| Lista de votações | `votacoes-{ano}.csv` (órgão, data, descrição, sim, não, proposição) | Na mesma resposta dos votos |
| Votação secreta | — | Marcada (`votacaoSecreta = "S"`): em 2026, 40 das 88, quase todas de autoridades (MSF, OFS) |
| Blocos formais | `GET /api/v2/blocos?idLegislatura=57`: 7 blocos, entre eles "UNIÃO, PP, PSD, REPUBLICANOS, MDB, Federação PSDB CIDADANIA, PODE" | Na lista de senadores, já lida pelo conector `senado_composicao` |

Tamanho dos arquivos da Câmara (cabeçalho HTTP, sem baixar), atualizados todo dia por volta das 7h UTC:

| Ano | Votos (CSV) | Votações (CSV) | Orientações (CSV) |
|---|---|---|---|
| 2023 | 42,8 MB | — | — |
| 2024 | 38,7 MB | — | — |
| 2025 | 58,2 MB | 15,8 MB (JSON) | 1,9 MB (JSON) |
| 2026 | 24,8 MB | 7,0 MB | 0,6 MB |

**Estimativa:** cada linha de voto tem cerca de 380 bytes, então 2026 soma uns 65 mil votos, ou umas 140 votações nominais de umas 460 presenças cada. No Senado, a busca do ano inteiro de 2026 veio numa resposta só: 1,7 MB em 2 s, com 88 votações, das quais 48 abertas.

## Quatro maneiras de separar

### 1. Concordância com a orientação do governo (recomendada para começar)

Para cada parlamentar: em quantas votações nominais ele votou igual à orientação do Governo, dividido pelo número de votações em que o Governo orientou **e** ele votou.

As regras seguem o que o dossiê (`docs/modulo_camara_votos.md`, F4) já pede para BH, com uma diferença: em BH a referência é o voto do líder, porque a Câmara Municipal não publica orientação; no Congresso há a orientação oficial.

- **Votações que entram:** só as que têm orientação `Sim` ou `Não` do Governo. Ficam fora as liberadas e as sem orientação; o Estadão contou que em 2019 o governo não orientou 31% das votações.
- **Votos que entram:** só `Sim` ou `Não` de quem votou. Abstenção, obstrução e ausência ficam fora da taxa.
- **Presença vai à parte:** "votou em 112 de 140". O Radar do Congresso conta a falta contra o parlamentar, o Basômetro não; mostrar as duas coisas separadas é mais claro que misturar.
- **Exceções:** fica fora quem presidia a sessão (na Câmara, o presidente só vota em casos previstos) e, no Senado, toda votação secreta. Nunca se tenta deduzir um voto secreto.
- **Mínimo de votações:** sempre mostrar o número de votações da conta e exigir um mínimo antes de mostrar a taxa. Para BH o dossiê sugere 20; no Congresso, 20 votações saem em uns dois meses de sessões.
- **Nome:** "concordância com o governo", não "governismo". O mesmo nome que o dossiê usa para BH.
- **Período:** por governo e por legislatura. A primeira conta é a partir de 1º/2/2027.

Para o site, três faixas iguais para todos: **base**, **meio** e **oposição**. Os cortes são decisão editorial do dono do projeto. A sugestão neutra são terços (até 1/3, de 1/3 a 2/3, acima de 2/3), e o corte fica escrito no método.

**Prós:** é simples, se explica em uma frase, é a mesma régua dos jornais e é a mesma conta nas duas casas.
**Contras:**
- Depende de o governo orientar.
- Mede o alinhamento com este governo, não ideologia.
- Pode ser alta para quem só vota o consenso. Como contraponto, mostrar em quantas votações divididas a pessoa acompanhou o governo, por exemplo aquelas em que a minoria passou de 20%.

### 2. Concordância com o próprio partido

Mesma conta, contra a orientação da bancada do partido ou federação. Mostra quem é dissidente e quanto cada partido vota unido. Vale como contraponto da primeira, não como bloco.

### 3. Blocos que saem dos votos (o passo seguinte)

Para cada par de parlamentares, em quantas votações em que os dois votaram eles votaram igual. Isso dá uma matriz de concordância, a mesma ideia que o dossiê propõe para BH. Dessa matriz:

- **Um eixo:** o primeiro componente principal (PCA) ordena todo mundo numa linha. No Brasil, essa linha costuma ser governo × oposição (Zucco e Lauderdale, 2011), e serve como ordem das cadeiras no hemiciclo.
- **Grupos:** um agrupamento hierárquico corta a matriz em grupos que votam juntos. Esses grupos podem cruzar partidos, como os parlamentares de partidos com ministério que votam contra o governo, que o Congresso em Foco listou.
- **W-NOMINATE** (Poole e Rosenthal) é o método clássico. Ele pede R ou uma biblioteca pesada, e o PCA dá quase a mesma primeira dimensão em Python puro: são 513 por 513 números, cabe com folga sem nova dependência.

**Cuidados:**
- Precisa de umas 30 votações para ficar estável; no começo da legislatura, os grupos oscilam.
- Os grupos não têm nome, então quem lê precisa de rótulos ("vota mais com o governo", "vota mais com o PL") tirados da própria conta, nunca escritos à mão.
- Mesmo critério para todos e explicação do método na fonte do gráfico.

### 4. Blocos formais

Já existem no Senado (agrupamento "Bloco") e dá para ler na Câmara (`/blocos`). Ficam como estão: dizem como se dividiram as comissões, não como se vota.

## Custo de coleta

| | Carga inicial | Rodada da coleta |
|---|---|---|
| Câmara | Um workflow à mão, como `carga-comissoes.yml`: os arquivos de votos e orientações dos anos pedidos. Com a legislatura nova, a carga é só de 2027 em diante. | API: `/votacoes?idOrgao=180&dataInicio=…` (o plenário) e, para cada votação nominal nova, `/votos` e `/orientacoes`. São umas 3 a 8 votações por semana de sessão, então 10 a 20 acessos por rodada. Cabe com folga nos 6 minutos por fonte. |
| Senado | Uma busca por ano (`/votacao`) e as orientações por período. | Uma busca dos últimos 60 dias e uma de orientações: 2 acessos. |

**Por que a API na rodada, e não o arquivo do ano:** o arquivo de votos de 2025 tem 58 MB e seria baixado inteiro quatro vezes por dia para trazer uns poucos votos novos. A API traz só o que mudou.

Uma ressalva do teste: com um acesso por segundo, a API da Câmara devolveu algumas respostas vazias ou fora do JSON. O conector precisa da espera do `connectors/http.py` e de tentar de novo. Uma votação nova sem votos ainda pode ser simbólica: ela só entra quando aparecerem votos.

**O que guardar:** um RawItem por votação, com id, data, descrição, proposição, orientações (bancada → voto) e votos (id do parlamentar → voto). Nada de dado pessoal além do que a ficha já tem (princípio 7).

**A conta de concordância** sai na exportação (`pipeline/exportar.py`, ao lado de `pipeline/parlamentos.py`). Cada parlamentar ganha `conta.concordancia = {com, de, presente, votacoes}`.

## No site

- **Hemiciclo:** um agrupamento novo, "Governo", ao lado de Partido, Gênero e Bloco. As cadeiras vão da oposição à base pela taxa, com as faixas **Oposição**, **Meio** e **Base**. A cor continua a do partido, o que deixa ver partido da base votando com a oposição e o contrário. Quem ainda não tem o mínimo de votações vai para uma faixa "Poucas votações".
- **Cartão e ficha:** "Votou com o governo em 87 de 112 votações (78%) · presente em 112 de 140".
- **Pista da gaveta fechada:** a barra base, meio e oposição, e "o governo ganhou X de Y votações nominais".
- **Fonte:** método, período, mínimo e cortes, sempre visíveis.
- **Depois:** a tela "votação a votação" do dossiê (F4), que serve para BH, Minas e Brasil com o mesmo componente.

## Próximos passos (um PR cada)

1. Conector `camara_votacoes`, com fixtures de uma votação nominal, uma simbólica e uma sem orientação do governo. **Feito** (`connectors/camara_votacoes.py`).
2. Conector `senado_votacoes`, com fixture de uma votação aberta e uma secreta, para garantir que a secreta fica fora. **Feito** (`connectors/senado_votacoes.py`).
3. Exportação: concordância com o governo e com o partido, presença e mínimo de votações, com testes nos números de controle de uma votação conferida à mão.
4. Site: agrupamento "Governo", cartão, ficha e pista.
5. Depois: matriz de concordância e eixo por PCA.

A Assembleia de Minas também tem votações nominais, mas não foi olhada aqui.

## Decisões do dono do projeto

- **Cortes das faixas:** os terços sugeridos, ou outros.
- **Mínimo de votações para mostrar a taxa:** 20, como em BH.
- **Fim de 2026:** mostrar ou não o fim da legislatura atual como histórico, já que a conta nova começa em fevereiro.

## Fontes

- Câmara dos Deputados, [dados abertos: API v2](https://dadosabertos.camara.leg.br/swagger/api.html) e [arquivos em lote](https://dadosabertos.camara.leg.br/arquivos/votacoesVotos/csv/votacoesVotos-2026.csv).
- Senado Federal, [dados abertos](https://legis.senado.leg.br/dadosabertos/docs/): `votacao` e `plenario/votacao/orientacaoBancada`.
- Estadão, Basômetro: [prêmio Information is Beautiful](https://www.informationisbeautifulawards.com/showcase/3820-basometro-how-much-support-does-the-government-have-on-the-house), [Gazeta do Povo](https://www.gazetadopovo.com.br/vida-publica/deputados-reeleitos-estao-menos-fieis-ao-planalto-am7pkdtj3n24fb0edgfgu83qq) e [Congresso em Foco, 2012](https://www.congressoemfoco.com.br/noticias/jornais-nucleo-duro-de-dilma-na-camara-encolhe-em-2012/).
- Congresso em Foco, [Radar do Congresso](https://www.congressoemfoco.com.br/tema/radar-do-congresso) e [quem votou a favor e contra o governo em 2023](https://www.congressoemfoco.com.br/area/congresso-nacional/veja-quem-mais-votou-a-favor-e-contra-o-governo-na-camara-em-2023/).
- Cesar Zucco, "Ideology or What? Legislative Behavior in Multiparty Presidential Settings", *Journal of Politics* 71 (2009).
- Cesar Zucco e Benjamin Lauderdale, ["Distinguishing Between Influences on Brazilian Legislative Behavior"](https://researchonline.lse.ac.uk/id/eprint/38085), *Legislative Studies Quarterly* (2011).
- Argelina Figueiredo e Fernando Limongi, *Executivo e Legislativo na nova ordem constitucional* (FGV, 1999).
