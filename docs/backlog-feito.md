# O que já foi feito

Itens concluídos que saíram do [backlog](backlog.md) em 20/12/2026, com o texto original. Guardam regras e motivos que ainda valem. Ao fechar um item do backlog, mova a linha para cá.

## Fontes públicas pela Lei de Acesso à Informação

- Regra no cliente HTTP, no CLAUDE.md e na ADR 0015
- **Diário Oficial de BH**, pela API que alimenta o site (`api-dom.pbh.gov.br`): decretos, leis, vetos, portarias, licitações, contratos e chamamentos na gaveta da Prefeitura (15/12/2026)
- **Projetos da Câmara de BH**, pelo resultado de cada reunião do plenário (15/12/2026): número, ementa, autoria e o que aconteceu. A busca de proposições continua recusando ("Pesquisa de fonte não autorizada"), mesmo com o formulário como a página envia: é recusa de fato, e fica registrada para o Placar. Projetos que ainda não foram a plenário só aparecem quando forem
- **Situação dos projetos no Senado**, pela API de dados abertos (15/12/2026): apresentados e votados na semana, com a situação atual ("Aprovado, foi à Câmara", "Virou lei", "Aguardando despacho")
- **Planalto e STF**, testados de novo em 15/12/2026, por todas as portas conhecidas. Recusa de fato, que vai para o Placar. Ver a tabela na [ADR 0015](decisoes/0015-fontes-publicas-seguem-a-lai.md). As leis federais continuam vindo pela Câmara dos Deputados. O Diário Oficial da União também ficou sem porta aberta: o site antigo redireciona para a página da Imprensa Nacional, e o INLABS pede conta
- **Mercosul**, revisto em 15/12/2026. Não é órgão brasileiro e a LAI não vale. O robots.txt libera, mas o site responde com um desafio de JavaScript (Cloudflare) a qualquer página e ao feed. Segue pela MercoPress, como já estava
- **Dados abertos de Minas**, pela API do portal (`dados.mg.gov.br`), começando pelas emendas de deputados estaduais (15/12/2026): quem indicou, para qual cidade e entidade, para quê e quanto já foi pago, em BH e em Minas. Outros conjuntos que valem um conector: voos oficiais do governador, viagens e diárias, convênios

## Um dia de BH, de ônibus (31/12/2026)

Quem chega e quem sai de cada pedaço da cidade, hora a hora, e para onde cada região vai de manhã: `/dia-de-onibus/`. Às 13h de uma quarta comum, o Centro, a Savassi e o Lourdes têm 53 mil pessoas a mais do que às 3h. A viagem da manhã que sai de Venda Nova tem 10,9 km; a que sai do Centro-Sul, 3,4 km. O Barreiro é a única região onde mais viagens ficam do que vão para o Centro-Sul.

- **O dado**: a matriz da bilhetagem, dia útil de 2/12/2026, antes da greve de 11/12. Outubro e novembro dão o mesmo retrato. A Prefeitura já junta as baldeações: cada linha é uma viagem inteira
- **LGPD**: o arquivo tem um código por cartão, e `pipeline.onibus` nem o pede. Só saem somas, em hexágonos de uns 900 metros; lugar com menos de 50 embarques e chegadas no dia, e caminho com menos de 10 viagens, não aparecem
- **O mapa**: hexágono cheio ganhou gente desde as 3h, vazado perdeu, e a área é quanta gente. A hora é a do embarque
- **Cuidados**: só viagem com cartão (dinheiro, carro, moto e a pé ficam de fora); o destino é estimativa da Prefeitura; a distância é em linha reta, a do meio da lista; "sai de" não é "mora em"
- **Atualizar**: `uv run python -m pipeline.onibus`, quando valer a pena. Com data, escolhe o dia: greve, feriado e férias enganam
- **Onde mexer**: dados em `pipeline/onibus.py`; contas e frases em `site/src/lib/contaDeOnibus.ts`, com teste

## Do que BH mais reclama (31/12/2026)

As reclamações à Ouvidoria da Prefeitura em 12 meses, por assunto, em "Para ver melhor" de Orçamento e gestão. De dezembro de 2025 a novembro de 2026 foram 35.527: 3 de cada 10 sobre saúde.

- **Todo dado vem da nuvem**: o conector `ouvidoria_bh` lê os arquivos do ano e do ano anterior uma vez por semana e guarda só contagem. Gênero, remédio e especialidade nem são pedidos; o protocolo serve para não contar duas vezes (o arquivo de 2024 repete a linha a cada etapa: 123.932 linhas para 44.791 manifestações)
- **Os assuntos são nossos**: a Prefeitura usa mais de mil serviços; as regras por palavra estão em `TEMAS`, na ordem em que valem. "Outros" fica com 11%, e o conector avisa se passar de 20%
- **Consultas, exames e cirurgias num assunto só**: em abril de 2026 nasceu o serviço "Consulta Especializada", que antes caía em "Consulta Médica de Saúde da Família". Separadas, a reclamação de especialista pareceria dobrar
- **Regional**: 32% não dizem, e o buraco é desigual (6 de cada 10 em ônibus, trânsito e impostos; 1 de cada 10 em consultas). Por isso cada regional é comparada com a média das que dizem, e não há placar de "qual reclama mais". O Hipercentro fica dentro da Centro-Sul
- **Ficou de fora**: como a reclamação terminou. "Gerou orientação" foi de 27% para 41% das manifestações de 2025 a 2026, "atendida" caiu de 44% para 29%, e a Prefeitura não explica a diferença entre as duas

## Prometido × entregue (31/12/2026)

O que a Prefeitura prometeu para o ano e o que entregou, meta por meta: `/prometido-entregue/`. Em 2025, 281 de 470 metas cumpridas (60%); em 2021, 39%.

- **Só ano fechado** (3º quadrimestre): em agosto, uma meta em zero ainda pode ter prazo em dezembro. O balanço sai em fevereiro; rodar `pipeline.metas` nessa hora
- **A resposta primeiro**, depois uma linha por área com um quadradinho por meta. A explicação oficial, sem mudar nada, só ao abrir
- **Por que não saiu**: as não cumpridas pelo motivo que a Prefeitura deu. A separação é nossa, por palavras (`MOTIVOS`), e vale o que aparece primeiro no texto. Em 17 metas, a explicação é só "Restrição: Administrativa" ou "Institucional"
- **Cuidados da conta**: a mesma meta vem em várias linhas e é somada; a reforma de 2025 deixou o previsto num órgão e o feito em outro (sem juntar, a assistência social inteira apareceria com zero); meta que só mudou de código fica de fora; porcentagem não se soma; cumprida é 95% ou mais
- **As obras** (BHMap) entram com o lugar e a situação. O cadastro não tem prazo, custo nem data, e inclui projetos
- **Onde mexer**: dados em `pipeline/metas.py`; contas em `site/src/lib/contaDeMetas.ts`, com teste; textos em `site/src/lib/metas.ts`

## Meu território (30/12/2026)

O que é melhor e o que é pior no pedaço da cidade de quem lê, ao lado de BH: `/meu-territorio/`.

A primeira versão, do mesmo dia, foi refeita a pedido do dono: era verbosa e complexa. Tinha 888 palavras à vista e uma busca com 490 bairros, e repetia tudo no painel e nas fichas. Ficou assim:

- **Escolher em dois passos**: a região (nove) e o bairro. Ou o mapa
- **O título é o bairro**, e não "Centro-Sul 4"
- **A lista já é a resposta**: pior que BH, melhor que BH, parecido, e "Para conhecer o lugar" (renda, favelas e obras, que só descrevem). Em cada grupo, primeiro o que mais foge da cidade
- **Uma linha por número**: nome, aqui, BH e os pontos dos territórios. O que conta, a ressalva e a fonte só ao abrir, e abrir pinta o mapa
- **Fora do painel e das fichas**: lá fica uma linha com o link
- **Regras**: diferença de até 5% é "parecido"; taxa de poucos casos (bebês, homicídio de jovens) usa a média de cinco anos; sem comparação com o passado quando a conta mudou no caminho (o que é a pé, em 2023)
- **Ficaram de fora**: creche, pobreza do CadÚnico e coleta seletiva, porque o dado por território não é confiável
- **Onde mexer**: textos em `site/src/lib/territorio.ts`; contas em `site/src/lib/noTerritorio.ts`, com teste; a escolha em `site/src/scripts/territorio/estado.ts`, que avisa os outros quadros pelo evento `territorio`
- **Cuidado**: o CSS global usa nomes comuns (`.eixo`, `.numeros`, `.linha`). Componente novo leva prefixo; `.eixo` em outro lugar derruba a navegação da capa

## "Para ver melhor": os quadros dos épicos (30/12/2026)

Cinco desenhos que respondem ao clique, no painel de números e nas fichas ([lista e fila](ideias/visualizacoes-adicionais.md)). Definições em `site/src/lib/quadros.ts`, desenhos em `site/src/components/quadros`.

- **Três contagens da violência**: saúde 235, polícia 342, Atlas 676, um ponto por morte de 2024. Cada conta tem a sua pilha, porque não são as mesmas pessoas
- **Calendário do calor**: Pampulha e Cercadinho, dia a dia, com o limite de "dia quente" na mão de quem lê. A Coleta mensal do Inmet passa a guardar a máxima de cada dia; `calor.json` é a base até lá
- **Sua parte da dívida**: ao vivo, do Siconfi. Na bruta, a dívida de Minas com a União entra uma vez só; na líquida, a da União já desconta o que os estados lhe devem, e a soma é simples
- **Relógio da cesta básica**: a conta do Dieese, de 220 horas, com o salário e a família à escolha
- **Nascer em BH**: 40 territórios em médias de 5 anos, desde 2002, com `?territorio=` na URL. Taxa de um ano só pula demais num território pequeno

## A água no painel (26 a 30/12/2026)

- **Água** ([ideias](ideias/hidrografia.md), [ADR 0019](decisoes/0019-mapas-da-agua-em-svg.md)): seis mapas (bacias, rios escondidos, estações, inundação, nascentes e rios na notícia), o quadro das capitais no Sinisa e o caminho da água
- **Esgoto no Arrudas e no Onça** (`pipeline/qualidade_agua.py`, 31/12/2026): a DBO de cada coleta do Igam perto da foz, desde 1997, contra o limite da lei (10 mg/L, classe 3). De 2021 a 2025, 35 de 40 passaram. As planilhas estão no repositório do Igam; não trazem o IQA pronto. À mão, uma vez por ano: acrescentar o item novo em `ITENS`
- **Placar das bacias, com dados de 2024** (30/12/2026): 146 mil moradores sem o esgoto na estação, e não 259 mil, e 51,5 mil em mancha de inundação, e não 40 mil. O BHMap ainda tem os índices do Plano de 2020; os de agora vêm do texto do Plano 2024-2027
- **Água guardada, automática** (`connectors/ana_sar.py`): o volume dos três reservatórios pela ANA, no lugar da Copasa, que não atende o GitHub. A conta é a mesma da Copasa (81,3% nas duas em 28/12/2026), e o cartão compara com um ano antes
- **Rios na notícia**: `pipeline/rios.py` acha no título e na linha fina os rios do cadastro da Prefeitura. "Serra" é bairro, "córrego da Serra" é rio. Das ocorrências, só as cheias: acidente com pessoa não acende o mapa. A Lagoa da Pampulha só conta quando o assunto é a água dela, não o show na orla

## Ficha do épico e "Como o Radar pensa" (26/12/2026)

- **B5. Ficha de cada épico**, em `/epicos/<épico>/` (`site/src/pages/epicos/[id].astro`, `site/src/lib/fichas.ts`): pergunta-guia, subtemas, o número que resume e, nos três fluxos, problemas (os números e as 5 notícias mais novas de cada subtema, primeiro as que o título põe nele), soluções (os casos de outras cidades) e política (as 6 leis e projetos mais novos que mudam regras). Em Referências, as fontes dos números, agrupadas, e o link para a pesquisa do épico; os estudos e relatórios entram quando o capítulo de Referências existir (C10, C12). Chega-se a ela pelo "Ver a ficha do épico", no fim da pergunta que aparece embaixo do chapéu, e pelo painel dos números
- **D18. "Como o Radar pensa"**, em `/como-o-radar-pensa/`: faixas e lugares, os cinco épicos, os três fluxos de Kingdon e a janela, as perguntas (quem paga, quem pediu a lei, qual é o problema aqui, comparado com quem), as duas lentes, como uma notícia cai num épico, o livro *Attensity!* (ADR 0013) e o que o Radar não faz. Link no rodapé, em "Sobre os dados", e no painel dos números

## Visão por épicos, ícones e comissões

- **Em alta segue o épico**: escolher um épico no chapéu troca a linha do Em alta pelos assuntos contados só nas notícias dele (até 12 por janela e lugar, para a página não crescer demais)
- **Pergunta do épico atrás de um "+"**: a caixinha de texto do chapéu virou um botão discreto, que mostra a pergunta ao passar o mouse ou ao tocar. As perguntas não repetem mais "BH"
- **Ícone do épico Orçamento e gestão**: sai o cofre, entram três barras
- **Ícones dos subtemas**, cada um uma variante do ícone do épico (`IconeEpico.astro`): o desenho do épico, menor, e um detalhe na frente. Aparecem nos botões de subtema do chapéu:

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
- **Visão por épicos escondida**, provisoriamente: o botão "Eixos | Épicos" do chapéu sumiu, e o endereço `#epicos` também não abre mais a visão. Volta com o desenho novo, abaixo (`VISAO_POR_EPICOS` em `navegacao.ts`)

## Próximo pacote fácil

- **Rolagem própria no cinema**: as três colunas rolam por dentro, como a agenda. A causa era um erro: o Astro escreve `data-rolagem="false"`, e as sessões de cinema, o Carnaval e a programação das casas mostravam tudo, sem limite
- **Manhã, tarde e noite** nos eventos: manhã das 5h às 11h59, tarde das 12h às 17h59, noite das 18h às 4h59 (a madrugada conta para o dia em que começou). Botões ao lado do calendário filtram; em "Com dia marcado" e nas sessões de cinema, cada dia se divide em manhã, tarde, noite e sem hora, com rótulo, e a ordem dos tipos passa a valer dentro de cada parte do dia
- **"Começou" e "em 2 h"**: evento de hoje que já começou fica em cinza, com um selo discreto; o que começa em até 5 horas mostra quanto falta. Conta feita no navegador, a cada minuto, no horário de Brasília
- **O que já começou fica recolhido**: em cada lista de eventos, um botão no alto ("16 já começaram hoje") abre e fecha os que já começaram
- **Tipos em pílulas** na agenda: filtro e cartão com cor forte, sem ícone (o dono preferiu sem); no calendário, marquinhas em forma de pílula, com a do tipo que mais aparece no dia mais larga

## Reestruturação: épicos e átomos

- **Épicos**, terceira dimensão da matriz: fechados em 12/12/2026 com os cinco do [briefing dos épicos](EPICOS_E_REFERENCIAS.md) ([ADR 0010](decisoes/0010-cinco-epicos.md)). O trabalho segue na seção "Épicos e Referências", abaixo
- Antes de fechar a lista de épicos: medir quantos itens cairiam em cada um ([cobertura](epicos/cobertura.md))

## Épicos e Referências

- **A1.** [`taxonomia.yaml`](taxonomia.yaml) com eixos, instâncias, os 5 épicos, subtemas, lentes, fluxos, palavras-chave e exemplos; uma [ficha](epicos/) por épico
- **A3, primeira fase.** Épicos e subtemas por palavras-chave na exportação, em notícias e leis; relatório de cobertura (`uv run python -m pipeline.cobertura`)
- **B4.** Mapa do todo (escondido desde 15/12/2026, até o desenho novo da visão por épicos): a visão por épicos, com o mapa (matriz épico × eixo) e o rio dos três fluxos de cada épico, e o chapéu de épicos sobre as três faixas (14/12/2026; versão anterior em `site-v1.9`, no ar em <https://20d3b640.radar-civico-bkk.pages.dev>). Opções e escolhas em [visual](epicos/visual.md)
- **B8, primeira fase.** Filtro de épico e subtemas na faixa de Economia, somado à linha de temas ([plano](epicos/filtros.md))
- **B8, segunda fase.** A linha de épicos substitui a de temas na Economia (13/12/2026; versão anterior em `site-v1.7`)
- **B9.** Iconografia dos 5 épicos: casa, gota, sol, três barras e duas pessoas, no filtro e nos cartões; os subtemas são variantes do ícone do épico (15/12/2026)
- **Fontes para os épicos fracos** (12/12/2026): editorias de Saúde, Educação e Meio ambiente da Agência Brasil e nove temas da Prefeitura (`pbh_temas`). Outras esperam a escolha do dono em [ideias de fontes](fontes_ideias.md#para-os-épicos-12122026)
- **C12, primeira fase.** "Cidades que resolvem": repertório de casos abaixo das notícias da Economia, seguindo o filtro de épico ([plano](epicos/casos.md))

## Para conversar

- **Leitura uma vez por dia**, por decisão do dono, apesar dos termos de uso ([ADR 0006](decisoes/0006-brazil-journal.md)). Só título, linha fina, link e data
- **Primeira versão, em BH**: obras (com a etapa, quando o título diz) e notícias de governo da Prefeitura; as agendas do prefeito e do vice, recolhidas, são só links
- **Nobel**: API oficial, dados livres
- **Cannes**: atualizado à mão uma vez por ano (`site/src/lib/cannes.ts`), porque os termos do festival proíbem até o link sem autorização

## Estrutura

- Três faixas verticais, uma por eixo: ao abrir uma, as outras duas se recolhem
- Menu de instâncias, sempre à mão
- Cabeçalho fixo com a marca, os eixos (com caixinha ao passar o mouse), a busca e as instâncias
- Notícias dentro do eixo e da instância delas
- O site abre no segundo eixo, em BH
- Período: 24 horas, 3 dias, 7 dias, 30 dias e 1 ano; a fonte virou filtro secundário
- Capa com o perfil real da serra do Curral
- Endereço público, refeito a cada coleta
- **A coleta dispara sozinha**: o Worker do Cloudflare (`disparador/`) chama a Coleta 4 vezes por dia, às 0h07, 6h07, 12h07 e 18h07 de Brasília, desde a noite de 11/12/2026, sem falhar um horário. O cron do GitHub segue ligado como reserva e dispara de vez em quando; a repetição não pesa, porque cada fonte é lida a cada 5 horas ou mais ([ADR 0014](decisoes/0014-disparo-pelo-cloudflare.md))
- Botão discreto de modo claro e escuro; o site abre sempre no claro
- Foto na cor do eixo (rosa, azul, amarelo) na notícia principal: 22 fotos livres de BH, Minas e Brasil, escolhidas pelo título e pelo tema. Para acrescentar uma, ver `site/ferramentas/fotos.mjs`
- Mais fotos no banco, por tema. Continuam faltando as do dono
- **Gênero, país e nota dos filmes** (TMDB), na lista de filmes. Falta: filtro por gênero e selo "filme brasileiro"
- **Faixa de foto em cada item** (piloto): notícias, eventos, filmes e leis. Abre ao passar o mouse; o crédito aparece depois de 3 segundos. O que pode ter foto própria está na [ADR 0006](decisoes/0006-fotos-dos-itens.md)
- **Capa: título, subtítulo e data.** "Radar Cívico" bem grande; embaixo, "Saia do scroll e ocupe o mundo" e a data
- **Sol e lua sobre a serra**: de dia, o sol anda de leste a oeste e sobe com a altura real, dourado e atrás da crista no nascer e no pôr; de noite, a lua com a forma de hoje (hemisfério sul). Balão com nascer e pôr do sol, horas de luz, fase da lua e até quando ela fica. Fases pelo algoritmo de Meeus, conferidas com as tabelas. Para ver outra hora: `?ceu=2026-12-13T18:05`
- **Previsão do tempo em BH**: ícone (sol, nuvem, chuva), máxima e mínima de hoje e, num quadrinho, os próximos dias. Fonte: INMET, que é oficial, permite a leitura e dá 5 dias, com hoje. O Open-Meteo fica de fora: o robots.txt não permite
- **"Mostrar menos"** ao lado do "Mostrar mais", que hoje só cresce
- **Filtro de fontes em grupos**: páginas públicas primeiro, depois jornais. Vai crescer com as fontes
- **Capa que muda com a instância**: BH, a serra do Curral; Minas, o Pico da Bandeira; Brasil, o país de norte a sul, com o Corcovado escondido num duplo clique em "Brasil"; Mundo, as Américas de ponta a ponta. Para mudar um relevo, ver `site/ferramentas/relevo.py`
- **Relevos escondidos**: o duplo clique no nome do lugar passa para o próximo. BH: serra da Piedade; Minas: o estado de norte a sul; Brasil: o Corcovado; Mundo: Europa, Ásia, África e o fundo dos oceanos
- **Botão de sugestões**: um aviãozinho de papel no cabeçalho, perto do claro e escuro (14/12/2026). Abre um formulário em que nada é obrigatório: eixo e instância em caixinhas de marcar; caixas de texto para novas fontes, funcionalidades (ou um gráfico, uma métrica) e outras ideias; nome e e-mail opcionais. O FormSubmit manda o e-mail de graça, com pote de mel contra robôs. Falta: confirmar o endereço no primeiro envio e trocar o e-mail no código pelo código que o FormSubmit manda
- **Assinatura**: "Desenvolvido com ♥ por Carlos Gallo 🐓" logo acima do rodapé; o clique abre o convite para um cafezinho por Pix. Falta a chave Pix (`site/src/lib/autor.ts`)
- **Rodapé mais enxuto**: só a hora da atualização e desde quando as notícias são guardadas; o resto (sobre os dados, relevo, fontes, créditos das fotos e TMDB) fica atrás de um "+" (14/12/2026)
- **Citação que muda a cada 12 horas**, embaixo de "Saia do scroll e ocupe o mundo": estoicos, teoria política, atenção, cidade, Brasil e lideranças de agora. Lista feita à mão, só com autoria conferida na fonte, troca por conta no navegador (sem coleta, sem IA). Pensadores, fontes e regras no [banco de citações](banco-de-citacoes.md). No ar com 11 frases; falta crescer a lista

## Cultura

- Agenda com filtro de tipo, dia, lugar e grátis, mais os filmes em cartaz
- Cinemas independentes (Belas Artes, Minas, Santa Tereza) e aviso de evento que sumiu da agenda
- Casas que a agenda da Prefeitura não cobre: Clube de Jazz, Café com Letras, Teatro Feluma
- Calendário clicável, com uma cor por tipo de programa
- **Com dia marcado e Em cartaz com o mesmo peso**: duas colunas, como projetos e leis na política, cada uma com rolagem própria (no celular, uma embaixo da outra e sem rolagem dentro de rolagem). Em cartaz mostra a data limite em destaque ("até 20 dez") e começa pelo que acaba antes
- **Ordem dos tipos**, para começar: oficinas e encontros, festas e feiras, teatro, shows, exposições, cinema. Vale dentro de cada dia: se valesse para a lista toda, os shows de hoje ficariam depois das oficinas de janeiro
- **Cinema em duas colunas**, embaixo da agenda: independentes e outros cinemas
- **Calendário com setas** para os próximos meses. A coleta passa de 30 para 90 dias, o que custa uma página a mais de leitura. Para trás, só até hoje
- **Dia marcado ou em cartaz**: em cartaz é o que dura mais de uma semana ([ADR 0008](decisoes/0008-hoje-ou-em-cartaz.md)). Cinema com título e bloco próprios; Carnaval e programação das casas em grupos que abrem
- **Só grátis em destaque**, acima dos outros filtros, e lugares em grupos (teatros, centros culturais, museus…); os grupos saíram em 14/12, ver abaixo
- **Agenda em três perguntas** (14/12/2026), dentro da gaveta Agenda: **Quando** (o dia em segmentos e os turnos no próprio calendário; resumo dos próximos 7 dias, com a parte grátis; os últimos dias de cartaz; a linha "Agora" na lista de hoje, com os que já começaram recolhidos acima dela), **O quê** (Cinema e Carnaval como gavetas do mesmo nível) e **Onde** (as casas com mais programas filtram a agenda, no lugar da fileira de tipos de lugar; espaço reservado para o mapa; programação no site da casa). Com a gaveta fechada, a pista mostra o calor de 14 dias; aberta, o resumo de 7 dias
- **Agenda única** (30/12/2026), a pedido do dono: saem o "Para sair", o gráfico dos próximos 7 dias e as gavetas Programas e Onde. A Cultura passa a ter **Agenda**, **Casas** e Notícias. Na Agenda, o dia vem primeiro, em botões grandes com a conta (Hoje, Amanhã, Fim de semana, 7 dias); Cinema e Carnaval viram tipos ([ADR 0008](decisoes/0008-hoje-ou-em-cartaz.md)), e os gêneros só aparecem com o Cinema escolhido. Fechada, ela mostra o calendário e os 6 próximos programas do dia e do tipo escolhidos. As contas deixam de incluir o que já começou. Em Casas, uma lista só, com as que têm apenas a programação do mês no Portal BH à parte. Textos de explicação cortados
- **Réveillon é do dia 31** (30/12/2026): a festa que vira a noite não aparece mais como programa de 1º de janeiro, e réveillon sem tipo claro na fonte conta como festa
- **Tipos em pílulas**: filtro de tipo em pílulas com cor forte e ícone, no lugar das bolinhas; o número do calendário sozinho diz pouco (12/12/2026)

## Política

- Projetos e leis em duas listas, lado a lado
- Três tipos que não se misturam: muda regra, homenagem, rotina
- Gráfico de temas dividido entre projeto e lei
- Filtro por deputado estadual
- **Filtro "quem propõe"**: comissões e órgãos em cima; embaixo, deputados agrupados por partido. Partidos e deputados com mais textos vêm primeiro
- Leis e decretos de BH, pela busca do site da Câmara
- Projetos e votações da Câmara de BH, pelo resultado das reuniões do plenário (15/12/2026). Falta: projetos que ainda não chegaram ao plenário (a busca de projetos recusa robôs) e o voto de cada vereador, que o resultado não traz
- Projetos e leis do Brasil, da Câmara e do Senado
- **Primeira fase**: termômetro do orçamento, para onde foi o dinheiro, investimento, folha contra o limite e dívida
- **De onde veio o dinheiro**: impostos, repasses e outras receitas
- **Emendas Pix**: quem mandou, quem recebeu, para quê e quanto já foi pago (Transferegov)
- **Gasto diário de BH**: pagamentos por dia e por empresa (dados abertos da Prefeitura, pela API, que entrega só as colunas pedidas)
- Emendas estaduais, pelo portal de dados de Minas (15/12/2026)

## Economia, espaço e vida

- Temas dentro do eixo: economia, obras e moradia, transporte, saúde, educação, meio ambiente, segurança
- Crimes, acidentes e tempo recolhidos num botão, sem destaque
- **Painel de números, primeira versão**: Selic, dólar, inflação e desemprego, cada um na sua instância (Banco Central e IBGE)
- **Em alta** (12/12/2026): uma linha de assuntos acima das faixas, do mais citado ao menos, com o número de notícias e um mapa de calor de cada um; janelas de 24 horas, 7 dias e 60 dias; clicar filtra o radar pelas notícias que o assunto contou, no período escolhido lá em cima, e abre a faixa onde elas estão. Sem IA ([ADR 0009](decisoes/0009-em-alta-sem-ia.md))

## Entender melhor

- **A mesma notícia em vários veículos vira um cartão só** (14/12/2026), sem IA: títulos com 75% das palavras em comum, até 48 horas de distância e os mesmos números. O cartão fica com quem publicou primeiro e mostra "também em", com o link de cada veículo; o filtro de fonte acha a notícia por qualquer um deles, e o Em alta conta cada notícia uma vez. Em 10 a 14/12, juntou 31 repetidas de 1.568, quase todas Agência Brasil republicada pelo Diário do Comércio, e Estado de Minas com O Tempo. Regras e exemplos em `pipeline/repetidas.py`
- Fontes: O Tempo, Nexo, Nexo Políticas Públicas, cultura da Prefeitura

## Mundo

- **Primeiros blocos de política**: ONU (em português), União Europeia, Estados Unidos, China e Mercosul, cada um com o seu botão
- **Primeiras fontes de cultura**: The Art Newspaper e Unesco (Patrimônio Mundial)
- **"Apenas notícias em português"**: caixinha na barra, desmarcada por padrão

## Fechados na revisão de 20/12/2026

Constavam abertos no backlog, mas já estavam no ar.

- **Diário Oficial de BH**, pela API (15/12/2026, [ADR 0015](decisoes/0015-fontes-publicas-seguem-a-lai.md))
- **Legislativo e Executivo em capítulos separados**: gavetas da Política (14/12/2026)
- **Notícia, dado público, painel e evento separados** dentro de cada faixa: quatro gavetas na Política, e o mesmo desenho na Economia e na Cultura, com a cor do eixo em degraus (14/12/2026). Uma variação visual pode ser vista antes num branch `previa/…`, rodando o workflow do site à mão
- **Arco do sol e da lua na capa**: do nascer ao pôr, com o astro andando conforme a hora, todo amarelo na última hora do dia, e a animação que se refaz a cada troca de relevo (15/12/2026)
- **Cores do calendário**: as bolinhas viraram pílulas com cor forte (12/12/2026)

## Depois de 20/12/2026

- **Coleta nos horários certos** (20/12/2026): o Worker do Cloudflare passou aos horários do dono (6h30, 11h, 12h30 e 18h; fim de semana, 7h e 15h), e o cron do GitHub da Coleta foi desligado, porque os dois juntos davam umas 7 coletas por dia ([ADR 0014](decisoes/0014-disparo-pelo-cloudflare.md))
- **Buraco branco no celular**: o dono confirmou em 20/12/2026 que se resolveu
- **Teste diário das fontes desligado** (20/12/2026): estourava o limite de 10 minutos todo dia desde 12/12 e não avisava nada. A coleta já abre uma issue quando uma fonte falha duas vezes. Para testar à mão: `uv run python -m pipeline.smoke`
- **Repositório público** (20/12/2026), para o GitHub Actions ficar sem limite de minutos ([ADR 0003](decisoes/0003-repositorio-privado.md))
- **Números fixos do painel ligados** (21/12/2026): aluguel e renda do trabalho (IBGE, no conector do SIDRA), assassinatos e roubos (Sejusp, uma vez por semana), nível dos reservatórios (Copasa, uma vez por dia) e dias de calor forte na Pampulha (Inmet, pelos arquivos anuais, a cada duas semanas). O resumo de cada um sai de `pipeline/painel.py`; sem ele, o cartão mostra o número conferido à mão. Os do Google Drive chegam pela issue mensal (`pipeline/arquivos_do_mes.py`)
- **Faixa do eixo aberto no computador** (22/12/2026): a faixa no tom da lombada, no alto do eixo aberto, aprovada em 15/12, foi ao ar só no computador. No celular o dono desativou o pedido. O PR 93 foi fechado: o arco do sol já estava no ar, e a agenda fechada vai ser refeita com rascunhos
- **CI mais leve** (22/12/2026): já levava uns 30 segundos e já usava o cache do uv. Agora roda só nos PRs (não repete na main depois do merge) e não roda quando o PR só mexe em texto (`.md`), nos rascunhos de `docs/ideias` ou no site, que tem o teste próprio no workflow Site. À mão, pelo botão "Run workflow"
- **Filmes por gênero e selo "Filme brasileiro"** (22/12/2026): na gaveta do cinema, "Só brasileiros" e um botão por gênero (os que aparecem em ao menos dois filmes, até 8), valendo para as sessões e para as duas listas de filmes. Os gêneros e países vêm do TMDB; sem eles, os gêneros do próprio cinema. O selo aparece também em coprodução, e o Brasil sai da lista de países
- **Local e preço por data** (22/12/2026): no Portal BH, a página do evento que muda de lugar (dois lugares na lista, festival ou "diferentes espaços" na descrição, até 15 por coleta, nos próximos 14 dias) é aberta, e o lugar do próximo dia sai da descrição, em lista ("21/12 – Ensaio no Mercado da Lagoinha") ou em prosa ("no dia 21 de dezembro, será a vez do Teatro da Biblioteca"). O grátis vem também do campo Entrada da página, quando a busca dos gratuitos não traz o evento. Nas casas, "entrada gratuita" ou "entrada franca" no texto vira grátis (Clube de Jazz); "entrada gratuita para crianças" não
- **Seis números que tinham sumido do painel** (30/12/2026): juros, dólar, abstenção, casas com uma pessoa só, solidão e cultura perto de casa. Três subtemas mudaram de nome na taxonomia, e o painel usava os antigos
- **Indicadores da Prefeitura no painel** (30/12/2026): dois conectores semanais, `indicadores_bh` (séries da cidade no arquivo dos ODS) e `rua_bh` (pessoas em situação de rua no cadastro, só a contagem). Mortes de bebês, mortes antes da hora, Ideb, reciclagem, água perdida e desemprego de jovens ganharam fonte oficial ou a história ano a ano, num gráfico de linha; o trabalho informal em BH é cartão novo. O último ano da saúde é preliminar e aparece tracejado. A espera por especialista deixou de comparar com 2023: o sistema de marcação mudou
- **Números novos da Prefeitura no painel** (30/12/2026): serviços a 10 minutos a pé (19% das moradias têm posto, creche, escola e esporte), cultura a 10 minutos a pé, por regional, feminicídios (18 mortes em 2025; o total de 49 do arquivo soma 31 tentativas) e falta de comida, com Minas e Brasil pelo IBGE. A população em mancha de inundação passou de 40 mil (dado de 2022) para 51,5 mil (2024), e a violência contra a mulher ganhou a série desde 2013
- **Painel dos épicos que conta a história** (30/12/2026, [ADR 0023](decisoes/0023-vereditos-com-regra.md)): "BH em um minuto", com o veredito dos cinco épicos à vista antes de abrir; cinco números por épico, com título que conclui e sinal calculado (melhorou, piorou, parado, fora da meta…), e os outros a um clique; método, ressalva e fonte no botão "?"; os casos de outras cidades dentro do problema que enfrentaram, com resultado medido ou marcados como ideia; e as leis mais novas de BH sobre o tema. Três casos novos: Campinas (água perdida), Liubliana (reciclagem) e Houston (pessoas em situação de rua). Corrigiu o ano do censo de rua da UFMG: é de 2022, não de 2024
- **Placar da cidade** (31/12/2026, [ADR 0024](decisoes/0024-placar-da-cidade.md)): "BH em um minuto" troca as cinco frases por números grandes: quantos pioraram, pedem atenção e vão bem; um número por épico, escolhido por regra; e a linha "O que mudou", com o valor de antes ao lado. Clicar num número abre o painel no cartão dele. O IBGE e o Banco Central passam a trazer também o período anterior
- **Escolas que surpreendem** (31/12/2026): cada escola de ensino médio é um ponto, com a renda dos alunos de um lado e a nota no Enem (2024 e 2025) do outro. Duas redes, dois gráficos, a mesma régua de nota: o Inep só mede a renda das particulares até 2015. Sem ranking nem lista das piores, porque o Inep desaconselha usar o Enem para comparar escolas. Só ganha destaque quem passa do esperado com folga, nos dois anos, em 8 das 10 provas e, nas estaduais, também no Saeb. Federais e militares aparecem à parte: têm regra própria de entrada
- **Quantos empregos cabem em uma hora** (01/01/2027): o mapa mostra, de cada pedaço de BH, que parte dos empregos se alcança em uma hora de transporte público, bicicleta, a pé ou de carro. Escolher o bairro ou o meio de transporte muda o mapa, as barras e as faixas de renda. Conta do Ipea, de 2019, só com empregos de carteira assinada e fora do serviço público

## Mapa de BH

- **Água**: o placar das 98 bacias (parte dos moradores cujo esgoto não chega à estação) e os rios escondidos (o tipo de canal de cada trecho), em SVG nos cartões do painel de Saneamento e clima, a partir do BHMap (26/12/2026, [ADR 0019](decisoes/0019-mapas-da-agua-em-svg.md)). Corrigiu o cartão do esgoto, que somava duas vezes quem não tem rede
- **Água, segunda leva** (29/12/2026): as estações de esgoto, com vazão e fonte ([lista](estacoes_agua.yaml)), e de onde vem a água de BH; as áreas de risco de inundação; e as 1.525 nascentes, pela qualidade
- **Água, o quadro do Sinisa** (30/12/2026): BH e as outras 26 capitais diante das metas de 2033, com dados de 2025. O esgoto tratado passou a ser medido por casa, como a ANA mede a meta (antes, o painel comparava a conta errada)
- **O caminho da água** (30/12/2026): do rio à estação, à torneira, ao esgoto e de volta ao rio, com faixas na largura do volume. De cada 100 litros tratados para BH, 37 se perdem antes da torneira
