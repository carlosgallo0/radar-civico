# Backlog

A ordem de trabalho, revista em 10/12/2026 a partir dos comentários do dono do projeto sobre o site. O [briefing](briefing.md) continua valendo para princípios e critérios.

**A ideia que organiza tudo:** cada item do Radar tem um **eixo** (Política; Economia, espaço e vida; Cultura) e uma **instância** (BH+, Minas, Brasil, Mundo). O eixo é a faixa e tem cor própria; a instância nunca usa cor. BH+ é a cidade com o entorno, sem instância separada. O Mundo fica por último.

A edição semanal **não** é prioridade. O que importa é a ferramenta trazer a informação na forma certa.

O desenho geral, os padrões dos pedidos e uma ordem possível estão no [mapa de ideias](mapa-de-ideias.md) (12/12/2026).

## Fontes públicas pela Lei de Acesso à Informação

Pedido de 15/12/2026. Órgãos públicos seguem a LAI, que manda permitir o acesso automatizado; o robots.txt deles não proíbe mais ([ADR 0015](decisoes/0015-fontes-publicas-seguem-a-lai.md)). Refazer as conexões nesta ordem:

- [x] Regra no cliente HTTP, no CLAUDE.md e na ADR 0015
- [x] **Diário Oficial de BH**, pela API que alimenta o site (`api-dom.pbh.gov.br`): decretos, leis, vetos, portarias, licitações, contratos e chamamentos na gaveta da Prefeitura (15/12/2026)
- [x] **Projetos da Câmara de BH**, pelo resultado de cada reunião do plenário (15/12/2026): número, ementa, autoria e o que aconteceu. A busca de proposições continua recusando ("Pesquisa de fonte não autorizada"), mesmo com o formulário como a página envia: é recusa de fato, e fica registrada para o Placar. Projetos que ainda não foram a plenário só aparecem quando forem
- [x] **Situação dos projetos no Senado**, pela API de dados abertos (15/12/2026): apresentados e votados na semana, com a situação atual ("Aprovado, foi à Câmara", "Virou lei", "Aguardando despacho")
- [x] **Planalto e STF**, testados de novo em 15/12/2026, por todas as portas conhecidas. Recusa de fato, que vai para o Placar. Ver a tabela na [ADR 0015](decisoes/0015-fontes-publicas-seguem-a-lai.md). As leis federais continuam vindo pela Câmara dos Deputados. O Diário Oficial da União também ficou sem porta aberta: o site antigo redireciona para a página da Imprensa Nacional, e o INLABS pede conta
- [x] **Mercosul**, revisto em 15/12/2026. Não é órgão brasileiro e a LAI não vale. O robots.txt libera, mas o site responde com um desafio de JavaScript (Cloudflare) a qualquer página e ao feed. Segue pela MercoPress, como já estava
- [x] **Dados abertos de Minas**, pela API do portal (`dados.mg.gov.br`), começando pelas emendas de deputados estaduais (15/12/2026): quem indicou, para qual cidade e entidade, para quê e quanto já foi pago, em BH e em Minas. Outros conjuntos que valem um conector: voos oficiais do governador, viagens e diárias, convênios
- [ ] **Licitações e contratos pelo PNCP** (abaixo, no Executivo). Desde 15/12/2026, o Diário Oficial de BH já mostra licitações e extratos de contrato. O PNCP somaria fornecedor e valor de forma estruturada, mas os itens se repetiriam: o dono decide se entra no lugar dos extratos do DOM ou só no "Quem recebe". A API respondeu ao robô em 15/12/2026, com 6 licitações e 36 contratos da Prefeitura na semana
- Fora desta rodada, por pedido do dono: agenda do vice-prefeito e BHAZ (que vai ter conversa própria)

**Prioridade da próxima rodada de funcionalidades:**

- [ ] **Placar da transparência**: uma página do Radar com cada órgão público que lemos ou tentamos ler, se permite a leitura automática, por onde (API, RSS, página) e, quando recusa, o motivo (robots.txt, 403, conexão derrubada, captcha) e o artigo da LAI que vale. A própria coleta gera o dado: cada recusa já vira erro registrado. Mostra os fatos, sem adjetivo, com a data da última tentativa

## Minutos do GitHub Actions

Pedido de 15/12/2026, para depois. O repositório é privado e o plano gratuito dá 2.000 minutos por mês. Na semana de 8 a 15/12, o ritmo projetado era de 3.600 a 4.600 minutos por mês: Coleta ≈1.700, Site ≈1.100–1.600, CI ≈550–1.000, Diário ≈280. A Coleta já passou de 8 para 4 rodadas em dia útil (6h30, 11h, 12h30, 18h) e 2 no fim de semana (7h, 15h), e o intervalo mínimo por fonte caiu de 5 para 1 hora.

- [ ] **Coleta mais rápida**: hoje leva em média 11 minutos (de 1 a 26). Ver quais fontes tomam o tempo (esperas do robots.txt, páginas lidas uma a uma) e o que pode correr em paralelo
- [ ] **Site mais rápido**: cerca de 1,4 minuto por montagem, e ele monta depois de cada coleta e de cada PR. Cache de dependências e das fotos, e não montar quando o radar.json não mudou
- [ ] **CI mais rápido**: cerca de 0,5 minuto, mas cobrado como minuto cheio por job, e roda no PR e de novo no merge. Juntar jobs, usar cache do uv e pular quando só mudou documentação

## Visão por épicos, ícones e comissões

Pedidos de 15/12/2026, separados pelo custo. O dono não quer gastar créditos agora: nada daqui começa sem ele pedir.

**Simples (pouco crédito)**, feitos em 15/12/2026 ([ADR 0016](decisoes/0016-conviver-na-cidade-e-macroeconomia.md)):

- [x] **Em alta segue o épico**: escolher um épico no chapéu troca a linha do Em alta pelos assuntos contados só nas notícias dele (até 12 por janela e lugar, para a página não crescer demais)
- [x] **Pergunta do épico atrás de um "+"**: a caixinha de texto do chapéu virou um botão discreto, que mostra a pergunta ao passar o mouse ou ao tocar. As perguntas não repetem mais "BH"
- [x] **Ícone do épico Orçamento e gestão**: sai o cofre, entram três barras
- [x] **Ícones dos subtemas**, cada um uma variante do ícone do épico (`IconeEpico.astro`): o desenho do épico, menor, e um detalhe na frente. Aparecem nos botões de subtema do chapéu:

  | Épico (ícone) | Subtema | Variante |
  |---|---|---|
  | Direito à cidade (casa) | Moradia | casa com uma árvore |
  | | Mobilidade | casa com um ônibus |
  | | Segurança | casa com um escudo |
  | Saneamento e clima (gota) | Saneamento | gota com uma torneira |
  | | Clima | gota com um sol |
  | IA e trabalho (sol) | IA e disrupções do trabalho | sol com nós de uma rede |
  | | Emprego e renda | sol com uma pasta |
  | | Empresas e investimentos | sol com uma fábrica |
  | Orçamento e gestão (três barras) | Finanças públicas | três barras crescentes com cifrão (o "R" não cabe no tamanho do botão) |
  | | Finanças privadas | cofrinho |
  | | Máquina pública | fachada de instituição (templo) |
  | | Macroeconomia | barra de minério de ferro |
  | Redes humanas (duas pessoas) | Conviver na cidade | duas pessoas com uma faísca |
  | | Aprendizado e atenção | duas pessoas com um capelo |
  | | Vida longa | duas pessoas com um coração |

- [x] **Visão por épicos escondida**, provisoriamente: o botão "Eixos | Épicos" do chapéu sumiu, e o endereço `#epicos` também não abre mais a visão. Volta com o desenho novo, abaixo (`VISAO_POR_EPICOS` em `navegacao.ts`)

**Mais crédito (estruturantes)**

- [ ] **Visão por épicos, desenho novo**: o mesmo desenho das faixas dos eixos, só que deitado. Duas partes:
  - **Faixa-mãe**: uma extensão do chapéu, por cima das faixas dos épicos, com um resumo parecido com o mapa de hoje (a matriz épico × eixo), mais bem explicado. Além da contagem, traz os **indicadores principais de cada épico e de cada subtema**. É um painel geral que também serve de menu: cada épico, subtema e indicador leva à faixa e à gaveta dele
  - **Uma faixa por épico**, todas fechadas, com a cor e o ícone do épico. Quem lê abre a que quiser, ou nenhuma. Aberta, a faixa mostra gavetas, como as dos eixos. Primeira versão simplificada, com o que já existe: **Problemas**, **Soluções** (a "janela" de hoje vira gaveta, sem jogar fora), **Notícias** e, depois, **Infográficos**. Mais adiante, talvez uma gaveta por subtema
- [ ] **Infográficos por épico**, cada um com os seus números:
  - Saneamento e clima: mapa de BH com a hidrografia e o que já está planejado nas [ideias da água](ideias/hidrografia.md)
  - Direito à cidade: mapa de BH pelo viés do transporte, com as regiões mais e menos afetadas; tempo médio de deslocamento por região de moradia; distância de casa ao trabalho, com mapa de calor de onde se mora e onde se trabalha. A Pesquisa Origem e Destino da RMBH é a candidata a fonte
  - Ocupar a cidade: mapa das referências de BH, os prédios históricos com ano e arquiteto, a partir da base do ITBI (reaproveitando o código e os aprendizados do Radar Imobiliário, que já trabalha com ela) e de catálogos de patrimônio, nas [ideias dos edifícios](ideias/edificios.md)
  - Os outros épicos ganham os seus quando houver os indicadores (item abaixo)
- [ ] **Indicadores-chave por subtema**: uma pesquisa encomendada ao Claude (pesquisa profunda) para dizer quais números importam em cada subtema, com fonte e frequência. Alimenta a faixa-mãe, os infográficos e o F21
- [ ] **Comissões em destaque**: uma gaveta com as comissões, os membros e os temas que estão discutindo (pautas e reuniões). Prioridade: **Câmara de BH**; depois a ALMG; por último, Câmara dos Deputados e Senado, que têm API aberta. Na Câmara de BH, a busca de proposições recusa o robô: vale testar a página das comissões antes de prometer

**Decidido em 15/12/2026:** "Ocupar a cidade" e "Convivência" viraram **Conviver na cidade**; "Conjuntura" virou **Macroeconomia**, separada de Máquina pública. **Em aberto:** o ícone de IA e trabalho fica mesmo sol?

## Próximo pacote fácil

Pedidos de 12/12/2026 que não dependem de decisão do dono.

- [x] **Rolagem própria no cinema**: as três colunas rolam por dentro, como a agenda. A causa era um erro: o Astro escreve `data-rolagem="false"`, e as sessões de cinema, o Carnaval e a programação das casas mostravam tudo, sem limite
- [x] **Manhã, tarde e noite** nos eventos: manhã das 5h às 11h59, tarde das 12h às 17h59, noite das 18h às 4h59 (a madrugada conta para o dia em que começou). Botões ao lado do calendário filtram; em "Com dia marcado" e nas sessões de cinema, cada dia se divide em manhã, tarde, noite e sem hora, com rótulo, e a ordem dos tipos passa a valer dentro de cada parte do dia
- [x] **"Começou" e "em 2 h"**: evento de hoje que já começou fica em cinza, com um selo discreto; o que começa em até 5 horas mostra quanto falta. Conta feita no navegador, a cada minuto, no horário de Brasília
- [x] **O que já começou fica recolhido**: em cada lista de eventos, um botão no alto ("16 já começaram hoje") abre e fecha os que já começaram
- [x] **Tipos em pílulas** na agenda: filtro e cartão com cor forte, sem ícone (o dono preferiu sem); no calendário, marquinhas em forma de pílula, com a do tipo que mais aparece no dia mais larga

## Reestruturação: épicos e átomos

Ideias de 12/12/2026 que mudam a estrutura do site. Proposta de desenho no [mapa de ideias](mapa-de-ideias.md#3-as-ideias-novas-com-uma-proposta-de-desenho).

- [x] **Épicos**, terceira dimensão da matriz: fechados em 12/12/2026 com os cinco do [briefing dos épicos](EPICOS_E_REFERENCIAS.md) ([ADR 0010](decisoes/0010-cinco-epicos.md)). O trabalho segue na seção "Épicos e Referências", abaixo
- [x] Antes de fechar a lista de épicos: medir quantos itens cairiam em cada um ([cobertura](epicos/cobertura.md))
- [ ] **Átomos e moléculas**: cada notícia, lei, evento ou número é um átomo com o mesmo esqueleto (tipo, título, data, fonte, foto, eixo, instância, tema, épico); listas e gráficos são moléculas; capítulos se recolhem e lembram se estavam abertos
- [ ] **Separar o que é notícia, dado público, painel e evento** dentro de cada faixa. Começou pela Política (14/12/2026): quatro gavetas, do macro ao micro (Legislativo, Executivo, Dados, Notícias → capítulos → gráficos e listas). Fechada, cada gaveta mostra uma pista do que guarda; as notícias vêm abertas, com os 3 ou 4 assuntos da semana. Economia e Cultura ganharam o mesmo desenho, com a cor do eixo em degraus (quanto mais aberta, mais clara): na Economia, Números, Cidades que resolvem e as notícias por épico; na Cultura, o que fazer hoje e a agenda, as duas abertas, os Prêmios no Mundo e as notícias por assunto. Uma variação visual pode ser vista antes num branch `previa/…`, rodando o workflow do site à mão
- [ ] **Trilho de navegação**: pontinhos na lateral, um por capítulo, com o nome ao passar o mouse e os vizinhos crescendo como uma onda, como nas conversas do Claude
- [ ] **Menu do átomo**: botão direito ou toque longo abre estrela, reclassificar, ligar a outro item, favoritar e apelidar (ver seção 5)
- [ ] Mais adiante: visão em quadro, como o Microsoft Planner, com colunas escolhidas por quem lê (período, tipo, tema, épico)
- [ ] Feeds paralelos com rolagem própria quando uma lista ficar cheia demais

## Épicos e Referências

O mapa de funcionalidades do [briefing dos épicos](EPICOS_E_REFERENCIAS.md#7-mapa-de-funcionalidades-vira-backlog) (12/12/2026), na ordem sugerida. É a lista do modo autônomo ("siga desenvolvendo o backlog"), aqui e não em issues ([ADR 0011](decisoes/0011-backlog-em-arquivo.md)). Antes de cada item, o checklist do briefing: qual fluxo ele ajuda a enxergar, se mostra quem paga e quem ganha, se compara com evidência. Pontas que só o dono decide: [ideias em aberto](ideias-em-aberto.md).

**A. Taxonomia e dados**

- [x] **A1.** [`taxonomia.yaml`](taxonomia.yaml) com eixos, instâncias, os 5 épicos, subtemas, lentes, fluxos, palavras-chave e exemplos; uma [ficha](epicos/) por épico
- [ ] **A2.** Tabelas `epico`, `subtema`, `item_epico` (peso 0–1) e `item_fluxo`. Espera a chave da Anthropic: antes disso, nada grava épico no banco ([ADR 0012](decisoes/0012-epicos-por-palavras-chave.md))
- [x] **A3, primeira fase.** Épicos e subtemas por palavras-chave na exportação, em notícias e leis; relatório de cobertura (`uv run python -m pipeline.cobertura`)
- [ ] **A3, segunda fase.** Reclassificar o acervo com o Haiku. Espera a chave e o ok do dono para o custo

**B. Navegação por épicos**

- [x] **B4.** Mapa do todo (escondido desde 15/12/2026, até o desenho novo da visão por épicos): a visão por épicos, com o mapa (matriz épico × eixo) e o rio dos três fluxos de cada épico, e o chapéu de épicos sobre as três faixas (14/12/2026; versão anterior em `site-v1.9`, no ar em <https://20d3b640.radar-civico-bkk.pages.dev>). Opções e escolhas em [visual](epicos/visual.md)
- [ ] **B4, depois.** Constelação (V3) no lugar dos botões do chapéu
- [ ] **B5.** Ficha de épico no site: pergunta-guia, subtemas, indicadores-âncora, notícias, referências, casos
- [ ] **B6.** Trilho lateral com dots (o "trilho de navegação" da reestruturação, acima): um por capítulo, prévia ao passar o mouse, o dot ativo acompanha a rolagem
- [ ] **B7.** Maximizar e minimizar capítulos, com o estado salvo no navegador (os "capítulos que se recolhem" do átomo). As gavetas das três faixas já lembram se estavam abertas
- [x] **B8, primeira fase.** Filtro de épico e subtemas na faixa de Economia, somado à linha de temas ([plano](epicos/filtros.md))
- [x] **B8, segunda fase.** A linha de épicos substitui a de temas na Economia (13/12/2026; versão anterior em `site-v1.7`)
- [ ] **B8, terceira fase.** ~~Menus com os épicos~~ (feito: o cabeçalho tem a visão de épicos; o chapéu filtra também a Política). Falta o "ver também" entre épico, eixo e bairro
- [x] **B9.** Iconografia dos 5 épicos: casa, gota, sol, três barras e duas pessoas, no filtro e nos cartões; os subtemas são variantes do ícone do épico (15/12/2026)

**C. Referências**

- [x] **Fontes para os épicos fracos** (12/12/2026): editorias de Saúde, Educação e Meio ambiente da Agência Brasil e nove temas da Prefeitura (`pbh_temas`). Outras esperam a escolha do dono em [ideias de fontes](fontes_ideias.md#para-os-épicos-12122026)
- [ ] **Avisos do INMET para BH**: alerta de chuva, calor e vento valendo, com grau de perigo (conector pequeno)
- [ ] **C10.** Conectores das fontes de referência, começando por ONU-Habitat, OCDE, BID, Ipea, FJP e Trata Brasil
- [ ] **C11.** Pipeline de classificação e resumo em português (o resumo usa IA: espera a chave)
- [x] **C12, primeira fase.** "Cidades que resolvem": repertório de casos abaixo das notícias da Economia, seguindo o filtro de épico ([plano](epicos/casos.md))
- [ ] **C12.** Capítulo Referências na faixa Economia, espaço e vida (estudos e relatórios), depois nas outras
- [ ] **C13.** Biblioteca de casos com o seed: Sobral, Fortaleza, Bogotá, Viena, Medellín, Barcelona, Estado de SP, C40 Cool Cities. Feitos em 13/12/2026, com outros dez, em [`casos.yaml`](casos.yaml); faltam Estado de SP e C40 ([plano](epicos/casos.md#pendente))
- [ ] **C14.** Destaque semanal de leituras por épico. Fim da fila: a edição semanal não é prioridade

**D. Filosofia aplicada**

- [ ] **D15.** Campo `fluxo` (problema, solução, política) em todos os itens. Aproveitar o pilar `demanda` e a tabela `pauta`
- [ ] **D16.** Selo "janela aberta" por subtema
- [ ] **D17.** "Quem defende, quem se opõe" em leis e projetos
- [ ] **D18.** Página "Como o Radar pensa", em linguagem simples

**E. Orçamento e gestão**

- [ ] **E19.** "Sua parte da dívida": por esfera e consolidado, bruta e líquida lado a lado, sem dupla contagem ([ADR 0013](decisoes/0013-pontas-dos-epicos.md)), com série histórica e juros por habitante
- [ ] **E20.** Painel de finanças das famílias: endividamento e custo de vida

**F. Indicadores e benchmarks**

- [ ] **F21.** Indicadores-âncora por épico, com fonte e data
- [ ] **F22.** "BH comparada com cidades parecidas" (IDSC-BR e CLP)

## Pacote fácil

Pedidos de 10/12/2026 que não dependem de nenhuma decisão do dono, em duas ondas.

**Primeira onda (feita):** capa com o subtítulo novo, "Mostrar menos", agenda em dois feeds, ordem dos tipos e cinema em duas colunas.

**Segunda onda (feita):** previsão do tempo na capa, calendário que avança, filtro "quem propõe" e filtro de fontes em grupos.

## Depois do pacote

1. Mapa de BH na cultura (seção 2)
2. Painel de números e obras públicas na economia (seção 4)
3. Câmara de BH: projetos, votações e fichas (seção 3)
4. Estrela e link pessoal (seção 5)

## Para conversar

Pontos que dependem de uma decisão do dono. Os três primeiros são prioridade, nesta ordem (10/12/2026).

### Prioridade 1: Brazil Journal e Metro Quadrado

- [x] **Leitura uma vez por dia**, por decisão do dono, apesar dos termos de uso ([ADR 0006](decisoes/0006-brazil-journal.md)). Só título, linha fina, link e data
- [ ] Pedir a autorização por escrito, que resolve a pendência dos termos

### Prioridade 2: capítulo do Executivo

Na faixa de Política, depois das leis e sem roubar espaço: três itens de cada, e o resto recolhido.

- [x] **Primeira versão, em BH**: obras (com a etapa, quando o título diz) e notícias de governo da Prefeitura; as agendas do prefeito e do vice, recolhidas, são só links
- [ ] **Grandes obras**, com valor e andamento. Os dados abertos da Prefeitura não servem: só trazem as 598 já concluídas, sem valor nem data. Procurar outra fonte
- [ ] **Diário Oficial de BH**, revisto em 14/12/2026. O site é só a vitrine de uma API (`api-dom.pbh.gov.br`), e o `robots.txt` dela fecha tudo; o Querido Diário parou em 25/03/2026; o Leis Municipais pede captcha. O que sai do diário por outros caminhos:
  - Leis e decretos: já vêm da Câmara de BH
  - Licitações, compras e contratos: **PNCP**, abaixo
  - Portarias, nomeações e licenciamento: só com autorização. Pedir à Prefeitura, pela Lei de Acesso à Informação, que libere a API para robôs ou publique os atos como dado aberto. Os dados abertos da Prefeitura (`ckan.pbh.gov.br`) estavam fora do ar em 14/12; testar de novo, porque podem ter alvarás
- [ ] **Licitações e contratos da Prefeitura, pelo PNCP** (Portal Nacional de Contratações Públicas, API aberta do governo federal, onde a Lei 14.133 obriga a publicar). Pelo CNPJ da Prefeitura (18.715.383/0001-40), de 1 a 14/12/2026: 17 licitações e compras diretas, com órgão, objeto e valor estimado (arroz, feijão, material hospitalar, energia), e 123 contratos, com fornecedor e valor (o maior, R$ 278 milhões para a Unimed-BH). Serve ao Executivo e ao "Quem recebe" das contas públicas. Faltam os CNPJs da Sudecap, BHTrans, Urbel e dos fundos municipais
- [ ] **Compromissos do prefeito e do vice na página**: o Google não permite a leitura automática da agenda do vice, e a do prefeito não foi encontrada
- [ ] Governo de Minas: separar, na Agência Minas, o que é do Executivo. O portal de dados abertos do Estado recusa a leitura automática
- [ ] Incluir o Executivo na busca

### Prioridade 3: cultura no mundo

- [x] **Nobel**: API oficial, dados livres
- [x] **Cannes**: atualizado à mão uma vez por ano (`site/src/lib/cannes.ts`), porque os termos do festival proíbem até o link sem autorização
- Oscar: o dono deixou de fora

### Sem prioridade ainda

- [ ] **Montanhas com as cores dos eixos**: 2 ou 3 versões para o dono escolher (seção 1)
- [ ] **Ícones do calendário**: pedem uma identidade visual, de preferência a mesma do mapa (seção 2)
- [ ] **Separar economia de vida** em Minas, Brasil e Mundo: falta decidir os grupos (seção 4)

## 1. Estrutura

- [x] Três faixas verticais, uma por eixo: ao abrir uma, as outras duas se recolhem
- [x] Menu de instâncias, sempre à mão
- [x] Cabeçalho fixo com a marca, os eixos (com caixinha ao passar o mouse), a busca e as instâncias
- [x] Notícias dentro do eixo e da instância delas
- [x] O site abre no segundo eixo, em BH
- [x] Período: 24 horas, 3 dias, 7 dias, 30 dias e 1 ano; a fonte virou filtro secundário
- [x] Capa com o perfil real da serra do Curral
- [x] Endereço público, refeito a cada coleta
- [x] **A coleta dispara sozinha**: o Worker do Cloudflare (`disparador/`) chama a Coleta 4 vezes por dia, às 0h07, 6h07, 12h07 e 18h07 de Brasília, desde a noite de 11/12/2026, sem falhar um horário. O cron do GitHub segue ligado como reserva e dispara de vez em quando; a repetição não pesa, porque cada fonte é lida a cada 5 horas ou mais ([ADR 0014](decisoes/0014-disparo-pelo-cloudflare.md))
- [ ] **Coleta vermelha quando a ALMG cai**: as 5 coletas que falharam de 12 a 14/12 tiveram a mesma causa. Nos horários em que poucas fontes estavam na vez (a `almg`, a `almg_noticias` e a `bhaz`; no dia 14, também a `fjp` e a `metro_quadrado`, com erros próprios), o site da ALMG não respondeu (ConnectTimeout e "Network is unreachable") e a BHAZ é sempre barrada pelo robots.txt (issue 55); como nenhuma fonte funcionou, a execução saiu com erro. Nada se perdeu: a coleta seguinte leu as duas fontes da ALMG. A decidir: pausar a BHAZ, que nunca funciona, e tentar a ALMG de novo depois de alguns minutos
- [x] Botão discreto de modo claro e escuro; o site abre sempre no claro
- [x] Foto na cor do eixo (rosa, azul, amarelo) na notícia principal: 22 fotos livres de BH, Minas e Brasil, escolhidas pelo título e pelo tema. Para acrescentar uma, ver `site/ferramentas/fotos.mjs`
- [x] Mais fotos no banco, por tema. Continuam faltando as do dono
- [x] **Gênero, país e nota dos filmes** (TMDB), na lista de filmes. Falta: filtro por gênero e selo "filme brasileiro"
- [x] **Faixa de foto em cada item** (piloto): notícias, eventos, filmes e leis. Abre ao passar o mouse; o crédito aparece depois de 3 segundos. O que pode ter foto própria está na [ADR 0006](decisoes/0006-fotos-dos-itens.md)
- [ ] Depois do piloto: o rosto do deputado nas leis, junto com a ficha do político
- [x] **Capa: título, subtítulo e data.** "Radar Cívico" bem grande; embaixo, "Saia do scroll e ocupe o mundo" e a data
- [x] **Sol e lua sobre a serra**: de dia, o sol anda de leste a oeste e sobe com a altura real, dourado e atrás da crista no nascer e no pôr; de noite, a lua com a forma de hoje (hemisfério sul). Balão com nascer e pôr do sol, horas de luz, fase da lua e até quando ela fica. Fases pelo algoritmo de Meeus, conferidas com as tabelas. Para ver outra hora: `?ceu=2026-12-13T18:05`
- [ ] Animação do sol e da lua na troca entre claro e escuro: ainda só anotado
- [ ] **Montanhas com as cores dos eixos**: a serra da capa em rosa, azul e amarelo, uma cor por eixo. A explorar: mostrar 2 ou 3 versões antes de escolher
- [x] **Previsão do tempo em BH**: ícone (sol, nuvem, chuva), máxima e mínima de hoje e, num quadrinho, os próximos dias. Fonte: INMET, que é oficial, permite a leitura e dá 5 dias, com hoje. O Open-Meteo fica de fora: o robots.txt não permite
- [x] **"Mostrar menos"** ao lado do "Mostrar mais", que hoje só cresce
- [x] **Filtro de fontes em grupos**: páginas públicas primeiro, depois jornais. Vai crescer com as fontes
- [ ] Código de cores: hoje é um tom por eixo. Conversar sobre o que mais deve ter cor (tipo, relevância, novidade)
- [ ] Ideia: trazer o menu de instâncias para dentro da própria faixa
- [ ] Capa que muda com o eixo: Palácio das Artes (cultura), Praça Sete, Cidade Administrativa (política)
- [x] **Capa que muda com a instância**: BH, a serra do Curral; Minas, o Pico da Bandeira; Brasil, o país de norte a sul, com o Corcovado escondido num duplo clique em "Brasil"; Mundo, as Américas de ponta a ponta. Para mudar um relevo, ver `site/ferramentas/relevo.py`
- [x] **Relevos escondidos**: o duplo clique no nome do lugar passa para o próximo. BH: serra da Piedade; Minas: o estado de norte a sul; Brasil: o Corcovado; Mundo: Europa, Ásia, África e o fundo dos oceanos
- [ ] Ideia: sortear o relevo da capa entre os do lugar marcado, em vez de deixar os outros escondidos
- [x] **Botão de sugestões**: um aviãozinho de papel no cabeçalho, perto do claro e escuro (14/12/2026). Abre um formulário em que nada é obrigatório: eixo e instância em caixinhas de marcar; caixas de texto para novas fontes, funcionalidades (ou um gráfico, uma métrica) e outras ideias; nome e e-mail opcionais. O FormSubmit manda o e-mail de graça, com pote de mel contra robôs. Falta: confirmar o endereço no primeiro envio e trocar o e-mail no código pelo código que o FormSubmit manda
- [x] **Assinatura**: "Desenvolvido com ♥ por Carlos Gallo 🐓" logo acima do rodapé; o clique abre o convite para um cafezinho por Pix. Falta a chave Pix (`site/src/lib/autor.ts`)
- [x] **Rodapé mais enxuto**: só a hora da atualização e desde quando as notícias são guardadas; o resto (sobre os dados, relevo, fontes, créditos das fotos e TMDB) fica atrás de um "+" (14/12/2026)
- [ ] **Endereço do site**: o atual está ok; mais adiante, um que passe mais credibilidade. Só anotado
- [x] **Citação que muda a cada 12 horas**, embaixo de "Saia do scroll e ocupe o mundo": estoicos, teoria política, atenção, cidade, Brasil e lideranças de agora. Lista feita à mão, só com autoria conferida na fonte, troca por conta no navegador (sem coleta, sem IA). Pensadores, fontes e regras no [banco de citações](banco-de-citacoes.md). No ar com 11 frases; falta crescer a lista

## 2. Cultura

- [x] Agenda com filtro de tipo, dia, lugar e grátis, mais os filmes em cartaz
- [x] Cinemas independentes (Belas Artes, Minas, Santa Tereza) e aviso de evento que sumiu da agenda
- [x] Casas que a agenda da Prefeitura não cobre: Clube de Jazz, Café com Letras, Teatro Feluma
- [x] Calendário clicável, com uma cor por tipo de programa
- [x] **Com dia marcado e Em cartaz com o mesmo peso**: duas colunas, como projetos e leis na política, cada uma com rolagem própria (no celular, uma embaixo da outra e sem rolagem dentro de rolagem). Em cartaz mostra a data limite em destaque ("até 20 dez") e começa pelo que acaba antes
- [x] **Ordem dos tipos**, para começar: oficinas e encontros, festas e feiras, teatro, shows, exposições, cinema. Vale dentro de cada dia: se valesse para a lista toda, os shows de hoje ficariam depois das oficinas de janeiro
- [x] **Cinema em duas colunas**, embaixo da agenda: independentes e outros cinemas
- [x] **Calendário com setas** para os próximos meses. A coleta passa de 30 para 90 dias, o que custa uma página a mais de leitura. Para trás, só até hoje
- [x] **Dia marcado ou em cartaz**: em cartaz é o que dura mais de uma semana ([ADR 0008](decisoes/0008-hoje-ou-em-cartaz.md)). Cinema com título e bloco próprios; Carnaval e programação das casas em grupos que abrem
- [x] **Só grátis em destaque**, acima dos outros filtros, e lugares em grupos (teatros, centros culturais, museus…); os grupos saíram em 14/12, ver abaixo
- [x] **Agenda em três perguntas** (14/12/2026), dentro da gaveta Agenda: **Quando** (o dia em segmentos e os turnos no próprio calendário; resumo dos próximos 7 dias, com a parte grátis; os últimos dias de cartaz; a linha "Agora" na lista de hoje, com os que já começaram recolhidos acima dela), **O quê** (Cinema e Carnaval como gavetas do mesmo nível) e **Onde** (as casas com mais programas filtram a agenda, no lugar da fileira de tipos de lugar; espaço reservado para o mapa; programação no site da casa). Com a gaveta fechada, a pista mostra o calor de 14 dias; aberta, o resumo de 7 dias
- [ ] **Cores do calendário mais evidentes**: as bolinhas confundem. Testar ícone com bolinha; pede uma identidade visual, de preferência a mesma do mapa
- [x] **Tipos em pílulas**: filtro de tipo em pílulas com cor forte e ícone, no lugar das bolinhas; o número do calendário sozinho diz pouco (12/12/2026)
- [ ] **Um feed por tipo grande** (música, teatro e dança, exposições, cinema), a testar. O cinema ainda está misturado com o resto
- [ ] **Cultura no mundo**, ideias: prêmios (Nobel de Literatura, Booker, Oscar, Cannes, Pritzker); brasileiros e mineiros premiados ou em cartaz lá fora; patrimônio da Unesco, com a Pampulha; o que do mundo passa por BH (filmes, turnês, exposições)
- [ ] **Mapa estilizado**: só o contorno de BH, fora de escala, com identidade visual de cada casa (Palácio das Artes, Café com Letras…). Clicar numa casa filtra; passar o mouse num evento faz o ícone da casa crescer de 15% a 20%. Calendário, mapa e lista se filtram entre si
- [ ] **Resumo da cultura**, a decidir: um painel animado com a contagem por casa, usando os ícones do mapa, e um "imperdível esta semana" com 3 ou 4 destaques (falta o critério)
- [ ] Filtro por regional
- [ ] Separar jazz, choro, concerto e MPB dentro de música; trilha de forró e danças
- [ ] Cultura de Minas e do Brasil: festivais, discos, datas comemorativas; editais
- [ ] Newsletter na quinta à tarde

Fontes pendentes:

- [ ] Cinemas sem agenda fácil de ler: Cine Graciano (Lagoinha) e Cine Cardume
- [ ] Newsletter Culturadoria: pausada, porque o Substack recusa o servidor da nuvem; por e-mail, junto com a Vem Curtir
- [ ] Newsletter Vem Curtir: só por e-mail, às quintas. O dono assina; falta decidir como a nuvem lê a caixa (senha de aplicativo do Gmail, de preferência numa conta só para isso)
- [ ] Cine Theatro Brasil: a página mostra só os 3 próximos eventos e não diz o ano; achar a data na página de cada evento
- [ ] Teatro da Assembleia: a agenda cultural abre só no dia de hoje; descobrir como pedir um período
- [ ] Fundação de Educação Artística: a agenda é texto livre na capa, sem marcação de data
- [ ] SouBH: agenda ampla, com data, casa e preço, mas em forma de notícia; medir a cobertura e os repetidos antes de adotar
- [ ] Casas sem agenda na web (Nicolau Bar, Mina Jazz Bar, Casa Outono, igrejas e corais): Instagram, só pela API oficial
- [ ] Sympla e Shotgun: a política da Sympla não permite, e o Shotgun recusa a leitura automática

## 3. Política

- [x] Projetos e leis em duas listas, lado a lado
- [x] Três tipos que não se misturam: muda regra, homenagem, rotina
- [x] Gráfico de temas dividido entre projeto e lei
- [x] Filtro por deputado estadual
- [x] **Filtro "quem propõe"**: comissões e órgãos em cima; embaixo, deputados agrupados por partido. Partidos e deputados com mais textos vêm primeiro
- [ ] **Dois capítulos, Legislativo e Executivo**: primeiro as leis, como hoje; depois o que a Prefeitura e o governo de Minas estão fazendo. Fontes: Diário Oficial, notícias da Prefeitura, agenda do prefeito, Agência Minas
- Aprovado pelo dono, a repetir em BH e no Brasil: projetos e decretos lado a lado, com as notícias embaixo
- [x] Leis e decretos de BH, pela busca do site da Câmara
- [x] Projetos e votações da Câmara de BH, pelo resultado das reuniões do plenário (15/12/2026). Falta: projetos que ainda não chegaram ao plenário (a busca de projetos recusa robôs) e o voto de cada vereador, que o resultado não traz
- [x] Projetos e leis do Brasil, da Câmara e do Senado
- [ ] Situação atual dos projetos federais: o Senado já informa (15/12/2026, pela API); falta a Câmara dos Deputados
- [ ] **Ficha do político**, nesta ordem: o que propõe, como vota, o que dizem dele e, agora, quanto gasta (verba do gabinete). Abre ao clicar na cabecinha do plenário
- [ ] **Plenário ilustrado**: uma cabecinha por cadeira (ficha ao passar o mouse), que se reorganiza com animação por partido, por esquerda, centro e direita, ou por homens e mulheres. Começa pelas 41 cadeiras da Câmara de BH; a mesma peça serve à Assembleia, à Câmara, ao Senado e, na ONU, a países e continentes. A posição política de cada um é preenchida pelo dono. Ele vai mandar exemplos
- [ ] Apelido ou título mais claro para uma lei (seção 5)
- [ ] Mudanças de 2027: nova Mesa Diretora e suplentes que assumem

### Contas públicas

Quanto cada governo arrecada, gasta e deve, em BH, em Minas e no Brasil. Um clique abre o detalhe. Fonte: Siconfi, do Tesouro, que atualiza a cada dois meses (folha e dívida, a cada quatro).

**Pedido de 12/12/2026: podar e responder perguntas**, em vez de empilhar dados. Está ficando disperso.

- [ ] **A cidade está saudável?** Arrecadação contra dívida e folha num só quadro, com semáforo pelos limites da Lei de Responsabilidade Fiscal
- [ ] Juntar os gráficos atuais em torno de três perguntas: está saudável, de onde vem e para onde vai, quem recebe
- [ ] **Quem recebe**: o gasto diário por empresa abre a ficha da empresa (CNPJ, atividade, desde quando existe, quanto recebeu no ano), com gráficos que abrem gráficos. Nunca chamar nada de "suspeito": mostrar os fatos. MEI pode expor uma pessoa (princípio 7): fica de fora ou sem o nome

- [x] **Primeira fase**: termômetro do orçamento, para onde foi o dinheiro, investimento, folha contra o limite e dívida
- [x] **De onde veio o dinheiro**: impostos, repasses e outras receitas
- [x] **Emendas Pix**: quem mandou, quem recebeu, para quê e quanto já foi pago (Transferegov)
- [x] **Gasto diário de BH**: pagamentos por dia e por empresa (dados abertos da Prefeitura, pela API, que entrega só as colunas pedidas)
- [ ] **Segunda fase, tempo**: rombo da previdência; "de cada R$ 100"; histórico corrigido pela inflação; dívida do Brasil em % do PIB (Banco Central)
- [ ] **Terceira fase, seguir o dinheiro**: repasses da União para Minas e BH; BH contra outras capitais
- [x] Emendas estaduais, pelo portal de dados de Minas (15/12/2026)
- [ ] Demais emendas (federais que não são Pix, e de vereadores): falta fonte. O Portal da Transparência barra robôs e o portal da Prefeitura não tem
- [ ] Uma vez por ano: atualizar a população em `pipeline/contas.py`

## 4. Economia, espaço e vida

O nome não é "Cidade" porque o eixo vale em todas as instâncias: é a vida no espaço, o que acontece. Não é feito só de notícias.

- [x] Temas dentro do eixo: economia, obras e moradia, transporte, saúde, educação, meio ambiente, segurança
- [x] Crimes, acidentes e tempo recolhidos num botão, sem destaque
- [ ] **Hierarquia de temas**: transporte, saúde e segurança são infraestrutura; definir os dois níveis. Em Minas, Brasil e Mundo, separar economia de vida sem gastar muito: as palavras-chave que já dão o tema servem de base, sem custo
- [ ] **Revisitar a classificação dos filtros iniciais**: faltam trabalho e classes sociais. Exemplo do dono: uma greve de ônibus não é só transporte, é também conflito de classes, operariado, CLT
- [ ] **Capítulo de mercado imobiliário**, com tema próprio (hoje está dentro de "Obras e moradia")
- [x] **Painel de números, primeira versão**: Selic, dólar, inflação e desemprego, cada um na sua instância (Banco Central e IBGE)
- [ ] **Painel de números, o que falta**: mercado imobiliário de BH, minério, emprego (Novo Caged), população
- [ ] **Obras públicas**: o que está em obra, quanto custa, em que pé está; revitalizações
- [ ] **Bairros**: filtro por bairro, a começar por Santo Antônio; construção civil, lançamentos, fachadas ativas, associações de bairro
- [ ] Empresas e indústrias que abrem e fecham; inovação e tendências
- [ ] Mais adiante: Bolsa por setor, empresas brasileiras listadas fora, preço de carro (FIPE), prévias do PIB, indicadores da Prefeitura, endividamento das famílias
- [ ] Tudo resumido e ligado à vida de quem lê
- [x] **Em alta** (12/12/2026): uma linha de assuntos acima das faixas, do mais citado ao menos, com o número de notícias e um mapa de calor de cada um; janelas de 24 horas, 7 dias e 60 dias; clicar filtra o radar pelas notícias que o assunto contou, no período escolhido lá em cima, e abre a faixa onde elas estão. Sem IA ([ADR 0009](decisoes/0009-em-alta-sem-ia.md))
- [ ] Em alta: ajustar as listas de palavras vazias e genéricas com o uso; a seta de crescimento aparece sozinha quando houver uma semana inteira guardada antes da atual
- [ ] Em alta: nome do assunto pela IA, uma vez por dia, se a contagem crua não bastar

## 5. Curadoria e relevância

- [ ] **Estrela**: segurar o dedo (ou o clique) em qualquer notícia, evento ou lei abre um menu para marcar como importante. Todos podem marcar, e a contagem dá relevância
- [ ] **Estrela vermelha**: a escolha do editor, que pode subir ao topo. O triângulo da bandeira de Minas foi cogitado, mas a estrela é mais clara
- [ ] **Link pessoal e link geral**: no pessoal, com login, o dono marca a estrela vermelha e corrige ou apelida títulos. Exige guardar dados de visitantes: rever a ADR 0004 antes
- [ ] Relevância das leis: em espera até a estrela existir
- [ ] **Reclassificar** (11/12/2026): botão direito num item abre um menu para trocar eixo, instância, tema ou épico. O item corrigido ganha uma marca, guardando o antes e o depois
- [ ] **Aprender com as correções, sem IA**: um relatório semanal mostra os erros mais comuns; o dono aprova, e a correção vira palavra-chave ou exceção em `pipeline/classificar.py`
- [ ] **Ligar itens** (12/12/2026): a lei com a notícia sobre ela, o evento com a matéria; favoritar
- [ ] **Voto dos visitantes** na classificação, com o voto do dono acima de todos. Exige guardar dados de visitantes (LGPD e ADR 0004)

## 6. Entender melhor

- [ ] IA dá a cada item eixo, instância, tema e relevância, no lugar das regras de hoje. Estimativa: de 2 a 4 dólares por mês, com uma síntese semanal. Falta a chave da Anthropic
- [x] **A mesma notícia em vários veículos vira um cartão só** (14/12/2026), sem IA: títulos com 75% das palavras em comum, até 48 horas de distância e os mesmos números. O cartão fica com quem publicou primeiro e mostra "também em", com o link de cada veículo; o filtro de fonte acha a notícia por qualquer um deles, e o Em alta conta cada notícia uma vez. Em 10 a 14/12, juntou 31 repetidas de 1.568, quase todas Agência Brasil republicada pelo Diário do Comércio, e Estado de Minas com O Tempo. Regras e exemplos em `pipeline/repetidas.py`
- [ ] **O mesmo assunto, um degrau abaixo**: as quatro notícias sobre a eleição de Diego Sanches na Câmara de BH dividem só de 50% a 60% das palavras, e a essa altura já há erros ("alerta de chuva em BH" com "em Contagem"). Pede outro critério, como nome próprio em comum, ou a IA
- [ ] Barra de equilíbrio: quantos veículos de cada lado cobriram (o dono preenche o `espectro`)
- [x] Fontes: O Tempo, Nexo, Nexo Políticas Públicas, cultura da Prefeitura
- [ ] Mais fontes: o dono escolhe em [ideias de fontes](fontes_ideias.md). Itatiaia, Hoje em Dia e Metrópoles MG não permitem ou não têm caminho

## 7. Mundo

Regra: gastar o mínimo de tokens (só feeds, sem IA). Pode ser em inglês.

- [x] **Primeiros blocos de política**: ONU (em português), União Europeia, Estados Unidos, China e Mercosul, cada um com o seu botão
- [x] **Primeiras fontes de cultura**: The Art Newspaper e Unesco (Patrimônio Mundial)
- [x] **"Apenas notícias em português"**: caixinha na barra, desmarcada por padrão
- [ ] **Grandes temas em discussão** na ONU, na União Europeia e nos Estados Unidos, além das notícias: agenda, resoluções, leis e grandes tratados
- [ ] **Mais blocos**: os países do Mercosul, a começar pela Argentina; União Africana (o RSS dela parou em 2025, e o da Africanews traz muito do resto do mundo); Ásia além da China
- [ ] **Inteligência artificial e tecnologia**: os grandes nomes da IA. Relevante "pra caramba"
- [ ] **Economia global**: indústrias em crescimento, grandes tratados e tendências em gestão de cidades
- [ ] **Painel de ações**: cotação das grandes empresas
- [ ] **Painel do PIB global** (a testar: API aberta do Banco Mundial ou do FMI)
- [ ] **Cultura mais cheia**: ficou pouco para as fontes que há. Mostrar outros indicados dos festivais e o histórico do Nobel de Literatura (a API que já usamos tem todos os anos). Cannes segue à mão, por causa dos termos
- [ ] **Brainstorm** de outras ideias para cultura no mundo

## Ideias guardadas

- **Sol e lua no cabeçalho**: um ícone discreto com um arco que vai do nascer ao pôr do sol em BH; o sol anda pelo arco conforme a hora em que a página é aberta. Na última hora antes do pôr do sol, o arco fica todo num amarelo de entardecer. À noite, a lua faz o mesmo caminho. Sutil, nada gritante
- **Agenda fechada já clicável**: com a gaveta de agenda fechada, o calendário e o mapa continuam à vista; clicar num dia do calendário abre a gaveta naquele dia
- **Eixo aberto mais claro, sobretudo no celular**: no celular as faixas dos eixos ficam na horizontal e confundem (na aba de economia aparece uma faixa escrita "Política" com informação embaixo). Ajuste: o eixo aberto, no azul claro, ganha uma faixa fina (não uma linha) no tom escuro da aba; no celular ela fica mais marcada. As abas minimizadas ficam um pouco mais finas, mas com o nome. O nome do eixo aberto aparece também, com a mesma hierarquia de texto das outras (hoje ele é omitido). Objetivo: quem não conhece a ferramenta saber em qual eixo está
- **Associação Aliança Verde**: monitorar (ver se há site, feed ou redes, e em qual eixo entra)

- **Agenda com um cabeçalho por dia**: o dia grande ("11, sexta-feira, dezembro") aparece uma vez, e os eventos dele vêm embaixo, só com foto e texto. O dono gostou muito da formatação e da ordem, mas preferiu manter o bilhete na agenda; pode servir em outra lista. O desenho está em [docs/ideias/cabecalho-por-dia.html](ideias/cabecalho-por-dia.html)

## 8. Depois

- [ ] Página e link próprios para cada assunto; notas, seguir assuntos, avisos no Telegram
- [ ] Quem mexe ponteiro; oferta × demanda; gasto fora do padrão; comparação com outras cidades
- [ ] Eleições (TSE), Instagram, Radar Imobiliário, Estilo de vida
- [ ] Edição semanal
