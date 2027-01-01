# Backlog

A ordem de trabalho, reorganizada em 20/12/2026 a partir de todos os pedidos do dono entre 10 e 16/12/2026. Aqui fica só o que está **aberto**; o que já foi ao ar está em [backlog-feito.md](backlog-feito.md). O [briefing](briefing.md) continua valendo para princípios e critérios, e o [mapa de ideias](mapa-de-ideias.md) mostra os padrões dos pedidos.

**A ideia que organiza tudo:** cada item do Radar tem um **eixo** (Política; Economia, espaço e vida; Cultura) e uma **instância** (BH+, Minas, Brasil, Mundo). O eixo é a faixa e tem cor própria; a instância nunca usa cor. BH+ é a cidade com o entorno, sem instância separada. O Mundo fica por último. Os cinco **épicos** atravessam os eixos e as instâncias.

A edição semanal **não** é prioridade. O que importa é a ferramenta trazer a informação na forma certa.

**Tamanho** (estimativa de esforço e crédito): 🟢 pequeno · 🟡 médio · 🔴 grande. **Novo** = pedido ou achado que não estava no backlog até 20/12/2026.

## Próximos passos

### Visualizações adicionais dos épicos (30/12/2026)

Fila decidida pelo dono. O detalhe, as fontes e os cuidados estão em [visualizações adicionais](ideias/visualizacoes-adicionais.md).

- **Início da fila**
  - [x] 🟢 Três contagens da violência, Calendário do calor, Sua parte da dívida, Relógio da cesta básica e Nascer em BH (30/12/2026), em "Para ver melhor", no painel e nas fichas
  - [x] 🟡 **Meu território** (30/12/2026): `/meu-territorio/`, com link no painel e nas fichas
  - [x] 🟡 **Prometido × entregue** (31/12/2026): `/prometido-entregue/`, com um quadro em Orçamento e gestão
  - [x] 🟡 **Escolas que surpreendem**: renda dos alunos × nota, pública e particular (31/12/2026, em `/escolas-que-surpreendem/`)
  - [x] 🟡 **Um dia de BH, de ônibus** (31/12/2026): `/dia-de-onibus/`, com um quadro em Direito à cidade
  - [x] 🟡 **Quantos empregos cabem em uma hora** (01/01/2027, em `/empregos-em-uma-hora/`)
  - [ ] 🟢 **Porta giratória do emprego**: espera o arquivo do Caged, pela issue do mês
- **Meio da fila**
  - [ ] 🟡 **Onde a sua renda compra**
  - [ ] 🟡 **A cidade que envelhece**
  - [ ] 🟡 **Calor × árvore × renda**
- **Final da fila**
  - [ ] 🔴 **Mapa das profissões** (a primeira deste grupo)
  - [ ] 🟢 **A cidade que muda de lugar**
  - [ ] 🟡 **Onde as empresas nascem**
  - [ ] 🔴 **O rio do dinheiro**

### Top 4 para escolher (26/12/2026)

Quatro itens que podem começar já: nenhum espera chave, conta nova nem decisão do dono. O dono escolhe quais entram agora.

1. 🟡 **Placar da transparência**. Uma página com cada órgão que lemos ou tentamos ler, por onde (API, RSS, página), se aceita a leitura automática e, quando recusa, o motivo e o artigo da LAI que vale. Quase todo o dado já existe: as recusas ficam registradas na coleta e na [ADR 0015](decisoes/0015-fontes-publicas-seguem-a-lai.md) (Planalto, STF, a busca de proposições da Câmara de BH, Portal da Transparência, Copasa fora do Brasil). Sem IA. Ver [Política](#4-política)
2. 🟡 **"A cidade está saudável?"**. Um quadro só, com arrecadação, dívida e folha de BH e um semáforo pelos limites da Lei de Responsabilidade Fiscal. O Siconfi já é coletado (`connectors/siconfi.py`, `pipeline/contas.py`); falta a pergunta e a poda dos gráficos de hoje. É a primeira das três perguntas das Contas públicas. Ver [Contas públicas](#5-contas-públicas)
3. ✅ **Comissões da Câmara de BH** (feito em 26/12/2026, primeira versão, junto com a gaveta dos vereadores). Uma gaveta com as comissões, os membros e o que estão discutindo, pela agenda da Câmara, que é aberta (a busca de proposições recusa o robô). É o primeiro passo para o plenário ilustrado e a ficha do político. Ver [Política](#4-política)
4. 🟡 **Coleta mais rápida e sem vermelho à toa**. Hoje a rodada leva de 5 a 30 minutos, e fontes paradas pintam a coleta inteira de vermelho: `metro_quadrado` com erro desde 24/12, `teatro_feluma` desde 21/12, BHAZ nunca, `almg` e `almg_noticias` caindo de vez em quando. Achar o que toma tempo, rodar em paralelo o que puder, tentar de novo as quedas por tempo esgotado e abrir issue para as que mudaram. Prepara o fechamento do repositório, que traz de volta o limite de 2.000 minutos por mês. Ver [Operação](#1-operação)

Ficaram de fora por esperar algo: **Ler a lei** (chave da Anthropic), **Carrossel por e-mail** (conta no Resend), **Painel dos épicos, segunda onda** (o dono dizer a prioridade) e **Letra e celular** (o site a 80% no computador já foi ao ar em 22/12, no [PR 165](https://github.com/carlosgallo0/radar-civico/pull/165); o celular espera o print do dono).

### Ordem de 20/12/2026

Ordem do dono em 20/12/2026.

**Agora**

1. 🟡 **Painel dos épicos, segunda onda**: a primeira está na gaveta Números (BH). O dono vai dizer o que é prioridade alta e voltar à visão por eixos ou por épicos. Ver [Épicos](#2-épicos)
2. 🟡 **Letra e celular**: o dono vai mandar um print. Ver [Estrutura, capa e celular](#8-estrutura-capa-e-celular)
3. 🟡 **Placar da transparência**. Ver [Política](#4-política)
4. 🔴 **Ler a lei e trazer um resumo**. Ver [Política](#4-política)

**Prioridade, mas não agora**

5. 🟡 **Contas que respondem perguntas**, a começar por "A cidade está saudável?". Ver [Contas públicas](#5-contas-públicas)
6. ✅ **Comissões da Câmara de BH**: primeira versão em 26/12/2026. Ver [Política](#4-política)
7. 🔴 **Mapa de BH**, uma peça só para quatro pedidos. Ver [Mapa de BH](#3-mapa-de-bh)
8. 🔴 **Visão por épicos, desenho novo**, depois da pesquisa. Ver [Épicos](#2-épicos)
9. 🔴 **Menu do item** (estrela, reclassificar, apelidar), que pede login. Ver [Curadoria](#9-curadoria)

## Esperando o dono

Cada linha trava um item. Decisões mais longas estão em [ideias em aberto](ideias-em-aberto.md).

| O que falta | O que destrava |
|---|---|
| **PNCP**: entra no lugar dos extratos de contrato do Diário Oficial, ou só no "Quem recebe"? | Licitações e contratos |
| **Arquivo do Novo Caged**: anexar na [issue do mês](https://github.com/carlosgallo0/radar-civico/issues/146), ou autorizar o FTP do Ministério do Trabalho | Porta giratória do emprego |
| **Espectro** das fontes: as 90 do catálogo estão em branco | Barra de equilíbrio |
| **Chave da Anthropic** e ok para o custo (de 2 a 4 dólares por mês) | A2, A3, C11 e a seção [Entender melhor](#10-entender-melhor) |
| **BHAZ**: pausar até a conversa própria que o dono quer abrir? Nunca funcionou na nuvem | Menos avisos e coletas em vermelho |
| Ícone de **IA e trabalho**: fica mesmo um sol? | Iconografia dos épicos |
| Subtema **"Memória da cidade"** em Redes humanas, para os textos sobre a história de BH? (**novo**, 13/12) | Hoje caem em "Outros" |
| **Conta no Resend** e a chave `RESEND_API_KEY` no GitHub Secrets | Carrossel semanal por e-mail |
| **Método para priorizar os rolês**, que o dono vai criar com o Claude ([Cultura](#7-cultura)) | "Para sair" e "imperdível da semana" |
| Sem pressa: **chave do Google Calendar** (agenda do prefeito, [PR 68](https://github.com/carlosgallo0/radar-civico/pull/68)), **chave Pix** e **confirmar o FormSubmit**, que manda um e-mail depois da primeira sugestão | O que está entre parênteses, o cafezinho e o formulário |
| Arrudas: o que fazer com os coletivos que só têm Instagram, e se o Radar terá **temas acompanhados** ([detalhe](ideias/rio-arruda.md)) | Acompanhar o PL 932/2026 |
| Água: cadastro na ANA ([detalhe](ideias/hidrografia.md)) | Nível e vazão do Arrudas |

## 1. Operação

- [ ] Mais adiante: o dono pretende fechar o repositório de novo. Antes disso, deixar a Coleta, o Site e o CI mais leves (abaixo), porque volta o limite de 2.000 minutos por mês
- [ ] 🟡 **Coleta mais rápida**: entre 5 e 30 minutos por rodada. Ver quais fontes tomam o tempo (esperas do robots.txt, páginas lidas uma a uma, quedas por tempo esgotado) e o que pode correr em paralelo
- [ ] 🟡 **Site mais rápido**: cache de dependências e das fotos, e não montar quando o radar.json não mudou
- [ ] 🟢 **Fontes que pararam**: ~~`gasto_bh`~~ (voltou em 21/12, com o portal da Prefeitura); `almg` e `almg_noticias` desde 18/12 ([127](https://github.com/carlosgallo0/radar-civico/issues/127), [128](https://github.com/carlosgallo0/radar-civico/issues/128)); BHAZ nunca ([55](https://github.com/carlosgallo0/radar-civico/issues/55)). São quedas por tempo esgotado, menos a BHAZ. Tentar de novo alguns minutos depois; hoje, quando só elas estão na vez, a coleta inteira sai em vermelho
- [ ] 🟡 **Fontes que não atendem fora do Brasil** (**novo**, 21/12/2026): o site da Copasa e o da Sejusp derrubam a conexão vinda do GitHub (ConnectTimeout), e daqui funcionam. A Sejusp passou para o portal `dados.mg.gov.br`, que atende; a Copasa ficou desligada, e o cartão "Água guardada" passou a ler a ANA (`ana_sar`, 30/12/2026). Pode ser a mesma causa das quedas da `almg` e da `almg_noticias`. Saída possível: rodar essas fontes de uma máquina no Brasil, o que pede conta nova (decisão do dono)
- [ ] 🟢 **Notícias sem hora** (**novo**, 16/12): parte das fontes informa só o dia, e a notícia fica gravada como 0h. Não conferido no banco; distorce a conta de horários e, talvez, a janela de 24 horas
- [ ] Uma vez por ano: atualizar a população em `pipeline/contas.py`

## 2. Épicos

O desenho atual (chapéu como filtro) fica. A visão por épicos está escondida desde 15/12/2026 (`VISAO_POR_EPICOS` em `navegacao.ts`) até o desenho novo. Fontes de verdade: [briefing dos épicos](EPICOS_E_REFERENCIAS.md) e as [fichas](epicos/). Antes de cada item, o checklist do briefing: qual fluxo ele ajuda a enxergar, se mostra quem paga e quem ganha, se compara com evidência. Os códigos (A2, B5…) são do [mapa de funcionalidades](EPICOS_E_REFERENCIAS.md#7-mapa-de-funcionalidades-vira-backlog).

**Visão por épicos**

- [x] **Indicadores-chave por subtema** (também F21): pesquisa em [indicadores](epicos/indicadores.md), avaliada pelo dono em 20/12/2026. Primeira onda na gaveta Números: o principal de cada épico com a gaveta fechada e, aberta, uma aba por épico com os subtemas. Os números que o robô já coleta se atualizam sozinhos; os demais vêm de `site/src/lib/painel.ts`, com data e link
- [ ] 🔴 **Desenho novo**: o mesmo das faixas dos eixos, só que deitado. Duas partes:
  - **Faixa-mãe**: uma extensão do chapéu, por cima das faixas dos épicos, com um resumo parecido com o mapa de hoje (a matriz épico × eixo), mais bem explicado. Além da contagem, traz os indicadores principais de cada épico e de cada subtema. É um painel geral que também serve de menu: cada épico, subtema e indicador leva à faixa e à gaveta dele
  - **Uma faixa por épico**, todas fechadas, com a cor e o ícone do épico. Aberta, mostra gavetas. Primeira versão, com o que já existe: **Problemas**, **Soluções** (a "janela" de hoje vira gaveta, sem jogar fora), **Notícias** e, depois, **Infográficos**. Mais adiante, talvez uma gaveta por subtema
- [ ] 🔴 **Infográficos por épico** (a fila nova está em [Próximos passos](#visualizações-adicionais-dos-épicos-30122026)):
  - Saneamento e clima: as [ideias da água](ideias/hidrografia.md). No ar: seis mapas, o quadro das capitais, o caminho da água e o esgoto nos rios ([feito](backlog-feito.md#a-água-no-painel-26-a-30122026)). Falta, nesta ordem:
    - [ ] 🟢 **Chuva do mês contra a média**, pelo Inmet
    - [ ] 🟢 **Rios que outras cidades recuperaram**, no repertório de casos: Madri (Madrid Río) e o Drenurbs, da própria BH, a conferir
    - [ ] 🟢 **COMUSA e CBH Rio das Velhas** na agenda de Política
  - Direito à cidade: regiões mais e menos afetadas pelo transporte; tempo médio de deslocamento por região de moradia; distância de casa ao trabalho, com mapa de calor de onde se mora e onde se trabalha. A Pesquisa Origem e Destino da RMBH é a candidata a fonte
  - Conviver na cidade: as [ideias dos edifícios](ideias/edificios.md), sobre o mapa de BH
  - Os outros ganham os seus quando houver os indicadores
- [ ] 🟡 **B4.** Constelação (V3) no lugar dos botões do chapéu. Opções em [visual](epicos/visual.md)
- [ ] 🟢 **B8.** "Ver também" entre épico, eixo e bairro
- [ ] **D15.** Campo `fluxo` (problema, solução, política) em todos os itens. Aproveitar o pilar `demanda` e a tabela `pauta`
- [ ] **D16.** Selo "janela aberta" por subtema
- [ ] **D17.** "Quem defende, quem se opõe" em leis e projetos
- [ ] **F22.** "BH comparada com cidades parecidas" (IDSC-BR e CLP)
- [ ] 🟢 Mostrar por que uma notícia caiu num épico (a palavra que achou), quando o menu do item existir

**Dados da Prefeitura nos épicos** (**novo**, 30/12/2026; [levantamento](epicos/dados-da-prefeitura.md))

Os dados por trás da fila acima. **Vale a ordem da [fila do dono](#visualizações-adicionais-dos-épicos-30122026)**: P4 é Meu território (no ar), P5 é Prometido × entregue (no ar), P6 é Um dia de BH, de ônibus (no ar), P7 é Do que BH reclama (no ar), e P8 serve a Onde a sua renda compra. `pipeline/territorios.py` traz o mapa, 12 números e as obras por território.

- [ ] 🟢 **Recorte por regional** nos cartões que já têm série (o resto do P1 e do P2, no ar desde 30/12/2026, está em [feito](backlog-feito.md)). Por território já dá, em Meu território
- [ ] 🟡 **P8. Preço do metro quadrado por bairro**, pelo ITBI, e os bairros que ganharam e perderam moradores de 2010 a 2022. Começa o capítulo de mercado imobiliário ([Economia](#6-economia-espaço-e-vida))

**Referências**

- [ ] **C10.** Conectores das fontes de referência, começando por ONU-Habitat, OCDE, BID, Ipea, FJP e Trata Brasil
- [ ] **C12.** Capítulo Referências na faixa Economia, espaço e vida (estudos e relatórios), depois nas outras
- [ ] 🟢 **C13.** Biblioteca de casos: faltam Estado de SP e C40 Cool Cities ([plano](epicos/casos.md#pendente))
- [ ] 🟢 **Avisos do INMET para BH**: alerta de chuva, calor e vento valendo, com grau de perigo (conector pequeno)

**Esperam a chave da Anthropic**

- [ ] **A2.** Tabelas `epico`, `subtema`, `item_epico` (peso 0–1) e `item_fluxo`. Antes disso, nada grava épico no banco ([ADR 0012](decisoes/0012-epicos-por-palavras-chave.md))
- [ ] **A3, segunda fase.** Reclassificar o acervo com o Haiku
- [ ] **C11.** Classificação e resumo das referências em português

## 3. Mapa de BH

Três pedidos separados precisam da mesma base: o contorno de BH, leve e com a cara do site. Vale desenhar uma vez e trocar as camadas.

- [ ] 🔴 **Cultura**, o pedido mais antigo (10/12): só o contorno, fora de escala, com um ícone para cada casa (Palácio das Artes, Café com Letras…). Clicar numa casa filtra; passar o mouse num evento faz o ícone da casa crescer de 15% a 20%. Calendário, mapa e lista se filtram entre si. Decidido em 30/12 ([ADR 0021](decisoes/0021-mapa-das-casas.md)): o Contorno esquemático no palco, ícone híbrido, clique que filtra e casa apagada fora do filtro. Feito: a tabela das casas com endereço e ponto (`docs/casas.yaml`) e o desenho do Contorno, com as casas de fora na borda e as linhas-guia, já no lugar do espaço reservado, a interação (o balão, o anel de "hoje", o clique ligado ao "Só em…" e o apagar pelos filtros) e o mapa vivo: o painel da casa no lugar, as regiões como filtro, a conta que muda com os filtros e a lista ligada ao mapa. Próximos passos, pedidos pelo dono em 30/12, quando disse que o mapa ainda parecia estático (do mais útil para o menos):
  - [x] **BH inteira, em escala** (feito em 30/12/2026, ADR 0021): uma segunda vista, com o contorno das 10 regionais (`pipeline/regioes.json`) e as casas no lugar real. Hoje as 18 casas da Pampulha, as de Venda Nova e as do Norte viram uma linha na borda de cima do desenho. O botão "Contorno · BH inteira" troca uma vista pela outra, com animação; o clique numa regional dá zoom nela e filtra
  - [x] **Zoom e arrasto** (feito em 31/12/2026, ADR 0021: botões + e −, Ctrl + roda, pinça, dois dedos no celular e os bairros bem de perto) (roda, pinça, botões + e −), com mais detalhe a cada nível: de longe, uma bolha por regional com o número de casas; de perto, as siglas e os nomes. Resolve também o celular, onde a sigla tem uns 7 px
  - [x] **Pontos de referência** (feito em 30/12/2026, ADR 0021): Praça Sete, Praça da Liberdade, Praça da Estação, Mercado Central, Rodoviária, Lagoa da Pampulha, Mineirão, as estações e o trilho da Linha 1 do metrô e as avenidas Afonso Pena e Amazonas, do BHMap (`pipeline/referencias.py`)
  - [x] **A semana no mapa** (feito em 31/12/2026, ADR 0021): uma régua de dias (hoje, amanhã… domingo) embaixo do mapa, e as casas acendem dia a dia; dá para tocar e ver o fim de semana se espalhando pela cidade. Usa o mesmo cálculo do anel de "hoje"
  - [x] **Uma vista só, com regiões somadas** (feito em 31/12/2026, ADR 0021): a pedido do dono, saiu o Contorno e o botão de tocar a semana; o mapa começa em Hipercentro + Centro-Sul, soma quantas regiões se quiser e se enquadra nelas; os filtros da Agenda e das Casas acompanham a rolagem numa tira
  - [x] **Mapa de calor por regional** (feito em 31/12/2026, ADR 0021: botão "Por morador", por 100 mil moradores, em logaritmo): programas por mil moradores em cada regional (os moradores já estão no `regioes.json`), e quanto disso é grátis. Liga com o épico Direito à cidade (cultura a pé) e com o painel de serviços a pé
  - [ ] **Celular**: uma faixa de casas que rola embaixo do mapa, sincronizada com ele, toque maior nas casas e o painel como gaveta que sobe de baixo
  - [x] **Perto de mim** (feito em 31/12/2026, ADR 0021), sem guardar nada: a pessoa escolhe um bairro ou uma estação de metrô, e o mapa mostra o que fica a 15 minutos a pé. A localização do aparelho fica só no navegador, se ela quiser
  - [ ] **Casa nova no mapa sem rodar à mão**: a Coleta geocodifica a casa nova pelo BHMap e refaz o `contorno.json`; hoje o `pipeline.mapa_casas` é à mão
- [ ] 🔴 **Edifícios de referência**: prédios históricos, com ano e arquiteto, a partir da base do ITBI e dos catálogos de patrimônio ([ideias](ideias/edificios.md)). Antes, ler o código e os aprendizados do Radar Imobiliário; falta o dono dizer a pasta ou o repositório
- [ ] 🔴 **Transporte**: os infográficos de Direito à cidade, acima
- [ ] **Ícones do mapa e do calendário** com uma identidade visual só

## 4. Política

- [ ] 🟡 **Placar da transparência**: uma página com cada órgão público que lemos ou tentamos ler, se permite a leitura automática, por onde (API, RSS, página) e, quando recusa, o motivo (robots.txt, 403, conexão derrubada, captcha) e o artigo da LAI que vale. A própria coleta gera o dado: cada recusa já vira erro registrado. Mostra os fatos, sem adjetivo, com a data da última tentativa
- [ ] 🔴 **Ler a lei e trazer um resumo** (**novo**, 20/12/2026, prioridade): hoje o cartão só leva à página onde se baixa o texto, ao menos na Câmara de BH. O Radar passa a baixar o documento, ler e mostrar um resumo em linguagem simples, com o link do original. Começa pela Câmara de BH; conferir o que cada casa entrega (PDF, HTML, digitalizado). Precisa da chave da Anthropic e de uma estimativa de custo antes; só para o que muda regra, não para homenagem e rotina
- [x] **Comissões e vereadores de BH** (26/12/2026): duas gavetas novas na Política. **Comissões**: as 9 permanentes e as CPIs e de estudo, com membros e cargos, dia fixo, assuntos, as últimas e as próximas reuniões e a última pauta (cada projeto e requerimento, autor, relator e o que aconteceu). **Vereadores**: os 41, por partido, com foto, bloco, lideranças, comissões e o que cada um assinou e relatou nas pautas lidas. Fontes `cmbh_comissoes` e `cmbh_vereadores`; ver a [ADR 0007](decisoes/0007-casas-legislativas.md). As leis de BH passaram a mostrar o partido de quem assina
- [ ] 🟡 **Comissões, o que falta em BH** (**novo**, 26/12/2026): ~~carregar o histórico das pautas de 2026~~ (feito em 29/12/2026: `pipeline/carga_comissoes.py`, pelo workflow "Carga das comissões"; a conta de cada vereador cobre 12 meses); presença em cada reunião (o plenário já publica "Vereadores presentes"); as pautas das CPIs, que ainda não se reuniram
- [ ] 🟡 **Comissões em destaque, outras casas**: a ALMG; depois Câmara dos Deputados e Senado, que têm API aberta
- [ ] 🔴 **Plenário ilustrado** ([módulo Câmara e votos](modulo_camara_votos.md), F1): ~~as 41 cadeiras de BH, cor por partido, agrupadas por bloco ou partido, cartão ao passar o mouse, anel em suplentes, quem mudou de partido e mulheres~~ (feito em 30/12/2026, na gaveta Vereadores; composição com começo e fim pela [ADR 0020](decisoes/0020-composicao-das-casas-e-tse.md)). Falta: comparar 2024 com hoje e o montador de maioria (Entrega 4); Assembleia, Câmara dos Deputados e Senado com o mesmo componente. Desde 30/12/2026, a pedido do dono, abre por partido, da esquerda para a direita pela nota dos cientistas políticos ([ADR 0021](decisoes/0021-esquerda-e-direita-dos-partidos.md)), com as mulheres primeiro em cada partido, faixas de esquerda, centro e direita, visão por gênero e tamanho por votos ou projetos; as fichas ficam ao lado, em três colunas. Falta também o anel em mulheres, que o dono pediu para depois
- [ ] 🔴 **Mapa de votos** ([módulo Câmara e votos](modulo_camara_votos.md), F3): ~~modo Cidade, vereador 2024~~ (feito em 31/12/2026, dados de `pipeline/mapa_votos.py`): cor do partido mais votado em cada uma das 436 áreas, força pela fatia dele, legenda que acende um partido, círculos do tamanho do eleitorado, cartão de cada área (`?area=81`) e o empate PL e PSD mostrado como empate. ~~Modo Candidato~~ (feito em 31/12/2026; o mapa passou para dentro da gaveta Vereadores, embaixo das fichas): busca por nome, número ou sigla (`?candidato=50099`, `?candidato=PT`), a fatia em cada área numa cor só, os 10 lugares com mais votos, quanto da votação vem dos 10% de áreas mais fortes comparado com a mediana dos eleitos, e a linha do escolhido no cartão de cada área. ~~Modo Região~~ (feito em 31/12/2026): clicar em áreas ou buscar um bairro ou uma escola (`?regiao=265.277.285`) e ver os 10 candidatos e os partidos mais votados ali, quantas vezes a fatia da cidade cada um teve, quem foi bem acima da média, comparecimento e brancos e nulos contra a cidade. O bairro é o do local de votação, não um contorno. Faltam: os votos por regional do modo Candidato e a escolha por regional e pelo contorno do bairro; os contornos de bairros e regionais (o dono baixa os arquivos da Prefeitura, que recusa o robô); prefeito 2024 e as eleições de 2026. Minas e Brasil entram pela lista de `site/src/lib/eleicoes.ts`, com o município como unidade
- [ ] 🔴 **Ficha do político**, nesta ordem: o que propõe (em BH, a primeira versão está no cartão de cada vereador desde 26/12/2026), como vota, o que dizem dele e quanto gasta (verba do gabinete). Abre ao clicar na cabecinha do plenário. O rosto do deputado nas leis entra junto
- [ ] 🟡 **Leis citadas na imprensa ganham destaque** (**novo**, pedido em 10/12): contar quantas notícias falam de cada lei ou projeto, como indício de relevância, sem depender só da mídia. Conversa com "ligar itens" ([Curadoria](#9-curadoria))
- [ ] 🟡 **Licitações e contratos pelo PNCP**: API aberta, testada em 15/12 com o nosso robô. Pelo CNPJ da Prefeitura (18.715.383/0001-40), de 1 a 14/12: 17 licitações e compras diretas e 123 contratos, com fornecedor e valor. Faltam os CNPJs da Sudecap, BHTrans, Urbel e dos fundos municipais. Espera a decisão do dono
- [ ] 🟢 **Agenda do prefeito na página**: espera a chave do Google (PR 68). O mesmo conector serve aos secretários. O link da agenda do vice no site está velho (para em 03/04/2025): o PR 68 já o tira
- [ ] **Grandes obras**, com valor e andamento, três à vista e o resto recolhido. O portal da Prefeitura só traz as concluídas, mas o BHMap tem 1.631 empreendimentos com a situação (60 em obra, 56 paralisados em 30/12/2026), que já estão no mapa de `/prometido-entregue/`. Faltam valor e prazo: procurar outra fonte
- [ ] **Governo de Minas no Executivo**: separar, na Agência Minas, o que é do governo. O portal de dados do Estado agora abre pela API: voos oficiais do governador, viagens e diárias e convênios valem um conector
- [ ] 🟢 Incluir o Executivo na busca
- [ ] **Projetos da Câmara de BH** que ainda não chegaram ao plenário (a busca recusa robôs) e o voto de cada vereador, que o resultado não traz
- [ ] **Situação dos projetos na Câmara dos Deputados** (o Senado já informa)
- [x] Dados abertos da Prefeitura (`ckan.pbh.gov.br`): voltaram ao ar, com 614 conjuntos, alvarás inclusive ([levantamento](epicos/dados-da-prefeitura.md), 30/12/2026)
- [ ] Mudanças de 2027: nova Mesa Diretora e suplentes que assumem

## 5. Contas públicas

Quanto cada governo arrecada, gasta e deve, em BH, em Minas e no Brasil. Fonte: Siconfi, do Tesouro, que atualiza a cada dois meses (folha e dívida, a cada quatro). **Pedido de 12/12/2026: podar e responder perguntas**, em vez de empilhar dados.

- [ ] 🟡 **A cidade está saudável?** Arrecadação contra dívida e folha num só quadro, com semáforo pelos limites da Lei de Responsabilidade Fiscal
- [ ] 🟡 Juntar os gráficos atuais em torno de três perguntas: está saudável, de onde vem e para onde vai, quem recebe
- [ ] 🔴 **Quem recebe**: o gasto diário por empresa abre a ficha da empresa (CNPJ, atividade, desde quando existe, quanto recebeu no ano), com gráficos que abrem gráficos. Nunca chamar nada de "suspeito": mostrar os fatos. MEI pode expor uma pessoa (princípio 7): fica de fora ou sem o nome
- [ ] **E19.** "Sua parte da dívida": ~~por esfera e consolidado, bruta e líquida, sem dupla contagem~~ (30/12/2026, [ADR 0013](decisoes/0013-pontas-dos-epicos.md)). Falta a série histórica e os juros por habitante
- [ ] **E20.** Painel de finanças das famílias: endividamento e custo de vida
- [ ] **No tempo**: rombo da previdência; "de cada R$ 100"; histórico corrigido pela inflação; dívida do Brasil em % do PIB (Banco Central)
- [ ] **Seguir o dinheiro**: repasses da União para Minas e BH; BH contra outras capitais
- [ ] Demais emendas (federais que não são Pix, e de vereadores): falta fonte. O Portal da Transparência barra robôs e o portal da Prefeitura não tem

## 6. Economia, espaço e vida

O nome não é "Cidade" porque o eixo vale em todas as instâncias: é a vida no espaço, o que acontece. Não é feito só de notícias.

- [ ] 🟡 **Painel de números, o que falta**: mercado imobiliário de BH, minério, emprego (Novo Caged), população
- [ ] 🟡 **Capítulo de mercado imobiliário**, com tema próprio (hoje está dentro de "Obras e moradia")
- [ ] 🔴 **Obras públicas**: o que está em obra, quanto custa, em que pé está; revitalizações
- [ ] 🔴 **Bairros**: filtro por bairro, a começar por Santo Antônio; construção civil, lançamentos, fachadas ativas, associações de bairro
- [ ] **Revisitar a classificação**: faltam trabalho e classes sociais. Exemplo do dono: uma greve de ônibus não é só transporte, é também conflito de classes, operariado, CLT
- [ ] **Separar economia de vida** em Minas, Brasil e Mundo, com dois níveis (transporte, saúde e segurança são infraestrutura). Os épicos já substituíram a linha de temas: rever se ainda é preciso
- [ ] Empresas e indústrias que abrem e fecham; inovação e tendências
- [ ] Mais adiante: Bolsa por setor, empresas brasileiras listadas fora, preço de carro (FIPE), prévias do PIB, indicadores da Prefeitura
- [ ] Tudo resumido e ligado à vida de quem lê
- [ ] Brazil Journal e Metro Quadrado: pedir a autorização por escrito, que resolve a pendência dos termos ([ADR 0006](decisoes/0006-brazil-journal.md))

## 7. Cultura

- [ ] 🟡 **Priorizar os rolês** (**novo**, 20/12/2026): um método do dono para dizer o que vale mais a pena, a ser criado em conversa. Depois de pronto, decide a ordem dos 6 próximos programas da Agenda fechada (hoje, pela data e pela hora) e o "imperdível da semana"
- [ ] **Resumo da cultura**: um painel animado com a contagem por casa, usando os ícones do mapa, e um "imperdível esta semana" com 3 ou 4 destaques (falta o critério)
- [ ] 🟡 **Um feed por tipo grande** (música, teatro e dança, exposições, cinema), a testar
- [ ] 🟢 **Filtro por região**: cada rolê já traz a região no `radar.json` (`regioes`, `bairro`, `municipio`), pelas 9 regionais e o Hipercentro ([ADR 0021](decisoes/0021-regiao-de-cada-role.md)). Falta o filtro na agenda e, no mapa da cultura, a contagem por região
- [ ] 🟢 **Diversificar a agenda** ([análise](fontes_ideias.md)): já entram os eventos licenciados, os centros culturais, o CCBB, o Espaço do Conhecimento UFMG e o guia do Culturaliza BH. Falta o Cine Theatro Brasil. A Obra ficou de fora por enquanto, com o leitor pronto no PR 238
- [ ] Separar jazz, choro, concerto e MPB dentro de música; trilha de forró e danças
- [ ] Cultura de Minas e do Brasil: festivais, discos, datas comemorativas; editais
- [ ] 🔴 **Carrossel semanal por e-mail** (**novo**, 20/12/2026): toda quinta, depois da Coleta das 11h, o robô escolhe os rolês, monta as imagens do Instagram (1080×1350) e os stories (1080×1920) e manda um e-mail ao dono com tudo e a legenda pronta, com os @ das casas. Começa só por Cultura. Envio pelo Resend (grátis), com `RESEND_API_KEY` no GitHub Secrets; disparo por `workflow_run` da Coleta, porque o Worker já usa os 5 crons
  - Páginas: capa ("ROLÊS DO FDS", três destaques por dia, faixa azul "Baratin, datezin ou com a tropa?" e "Arreda »", data num retângulo vermelho), quinta e sexta (só a partir das 17h), sábado e domingo (DIA e NOITE; sábado 6+6, domingo 9+3, com pelo menos 3 de manhã e 3 de tarde), "Agenda aí" (5 roteiros prontos: Baratin, Datezin, Com a tropa, Tô sozin, Molecada), Corre que acaba / Acabou de chegar, Dança (forró por dia, com @) e Cinema (8 filmes, cinemas independentes primeiro, nota de que é só uma seleção)
  - Visual: títulos em caixa-alta vermelha e azul, dois beges com divisa inclinada, fotos em ocre, pílula `hora | TIPO | Grátis` na cor do tipo de evento. Em texto corrido, "fds" em minúsculas
  - Imagens, nesta ordem: a do cinema ou da casa; a da distribuidora (Pandora e Imovision liberam a leitura); foto livre do Wikimedia Commons; cartaz só com texto. Do TMDB, nunca recortada nem recolorida
  - Prova feita à mão em 20/12/2026 para segunda a quarta, 21 a 23/12, com capa, 7 páginas, stories e legenda. Faltam: a escolha automática (nota de 0 a 1 por evento), a leitura das páginas para achar sessões e @, o e-mail e os testes
- [ ] 🟢 **Cobertura na véspera** (**novo**, 20/12/2026): de todos os rolês de sexta, sábado e domingo desde o início da coleta, quantos por cento já estavam no banco (primeiro `coletado_em`) **na quinta**, depois das 11h. Três números, um por dia. Depois, a mesma conta **na sexta** (sexta, sábado e domingo) e **no sábado de manhã** (só sábado e domingo). Serve para decidir o melhor dia de publicar o carrossel

**Fontes pendentes**

- [ ] Cinemas sem agenda fácil de ler: Cine Graciano (Lagoinha) e Cine Cardume
- [ ] Newsletters Vem Curtir e Culturadoria, só por e-mail. O dono assina; falta decidir como a nuvem lê a caixa (senha de aplicativo do Gmail, de preferência numa conta só para isso)
- [ ] Cine Theatro Brasil: a página `/programacao/` lista 8 ou mais eventos (a capa, só 3), mas não diz o ano; achar a data na página de cada evento
- [ ] Teatro da Assembleia: a agenda cultural abre só no dia de hoje; descobrir como pedir um período
- [ ] Fundação de Educação Artística: a agenda é texto livre na capa, sem marcação de data
- [ ] SouBH: agenda ampla, com data, casa e preço, mas em forma de notícia; medir a cobertura e os repetidos antes de adotar
- [ ] Casas sem agenda na web (Nicolau Bar, Mina Jazz Bar, Casa Outono, igrejas e corais): Instagram, só pela API oficial
- [ ] Sympla e Shotgun: a política da Sympla não permite, e o Shotgun recusa a leitura automática
- [ ] 🟡 **Carnaval num lugar só** (**novo**, 20/12/2026): achar uma fonte central com os blocos e os ensaios (data, hora, local, preço e @ do bloco). Hoje só chega o que o Portal BH publica, e nem todo bloco está lá. Olhar a Belotur, a Casa do Carnaval, a lista oficial de desfiles da Prefeitura e os coletivos de blocos

## 8. Estrutura, capa e celular

- [ ] 🟢 **Letra grande demais no computador** (**novo**, 14/12): o dono usa o navegador a 80% porque a 100% fica grande. O topo foi espremido, mas o tamanho geral da letra não mudou. Ele vai mandar um print com a letra que quer
- [ ] 🟡 **Revisar o site no celular** (**novo**, 20/12): o dono acha que não está bom. Testar a responsividade tela por tela
- [ ] 🟡 **Trilho de navegação** (B6): pontinhos na lateral, um por capítulo, com o nome ao passar o mouse, o ponto ativo acompanhando a rolagem e os vizinhos crescendo como uma onda, como nas conversas do Claude
- [ ] 🔴 **Átomos e moléculas**: cada notícia, lei, evento ou número é um átomo com o mesmo esqueleto (tipo, título, data, fonte, foto, eixo, instância, tema, épico); listas e gráficos são moléculas; todo capítulo se recolhe e lembra se estava aberto (B7; as gavetas das três faixas já fazem isso)
- [ ] Mais adiante: visão em quadro, como o Microsoft Planner, com colunas escolhidas por quem lê (período, tipo, tema, épico)
- [ ] Feeds paralelos com rolagem própria quando uma lista ficar cheia demais
- [ ] **Montanhas com as cores dos eixos**: a serra da capa em rosa, azul e amarelo. Mostrar 2 ou 3 versões antes de escolher
- [ ] Capa que muda com o eixo: Palácio das Artes (cultura), Praça Sete, Cidade Administrativa (política)
- [ ] 🟢 Sortear o relevo da capa entre os do lugar marcado, em vez de deixar os outros escondidos
- [ ] Animação do sol e da lua na troca entre claro e escuro
- [ ] 🟢 **Crescer as frases da capa**: hoje são poucas. Próximas datas boas: 5/6, 7/9, 20/11 e 12/12. Ideias: uma página com todas as frases e fontes, e sugestões de visitantes ([banco de citações](banco-de-citacoes.md))
- [ ] Código de cores: hoje é um tom por eixo e uma cor por épico. Conversar sobre o que mais deve ter cor (tipo, relevância, novidade)
- [ ] Ideia: trazer o menu de instâncias para dentro da própria faixa
- [ ] Fotos do dono no banco de fotos
- [ ] **Endereço do site:** o nome é Democa desde 20/12/2026, e o site mudou para <https://radar-civico-bhz.pages.dev> (o endereço antigo redireciona). `democa.dev` fica para quando o dono comprar o domínio.

## 9. Curadoria

Tudo aqui guarda dados de quem usa: rever a [ADR 0004](decisoes/0004-site-em-astro.md) e a LGPD antes. Começa só para o dono, com login.

- [ ] 🔴 **Menu do item**: botão direito ou toque longo em qualquer notícia, evento ou lei. É a peça que carrega as outras desta seção
- [ ] **Estrela**: todos podem marcar, e a contagem dá relevância, inclusive às leis
- [ ] **Estrela vermelha**: a escolha do editor, que pode subir ao topo
- [ ] **Link pessoal e link geral**: no pessoal, com login, o dono marca a estrela vermelha e corrige ou apelida títulos
- [ ] **Apelidar**: um título mais claro para uma lei, além do original
- [ ] **Reclassificar**: trocar eixo, instância, tema ou épico. O item corrigido ganha uma marca, guardando o antes e o depois
- [ ] **Aprender com as correções, sem IA**: um relatório semanal mostra os erros mais comuns; o dono aprova, e a correção vira palavra-chave ou exceção em `pipeline/classificar.py`
- [ ] **Ligar itens**: a lei com a notícia sobre ela, o evento com a matéria; favoritar
- [ ] **Voto dos visitantes** na classificação, com o voto do dono acima de todos

## 10. Entender melhor

- [ ] IA dá a cada item eixo, instância, tema e relevância, no lugar das regras de hoje. Falta a chave da Anthropic
- [ ] **O mesmo assunto, um degrau abaixo** das notícias repetidas: as quatro notícias sobre a eleição de Diego Sanches na Câmara de BH dividem só de 50% a 60% das palavras, e a essa altura já há erros ("alerta de chuva em BH" com "em Contagem"). Pede outro critério, como nome próprio em comum, ou a IA
- [ ] **Em alta, variações** (**novo**, 14/12): "esquentando" e "esfriando", e a matriz com o assunto número 1 de cada eixo × instância. Já há uma semana de histórico; conferir se a seta de crescimento apareceu
- [ ] Em alta: nome do assunto pela IA, uma vez por dia, se a contagem crua não bastar
- [ ] Barra de equilíbrio: quantos veículos de cada lado cobriram (o dono preenche o `espectro`)
- [ ] Mais fontes: o dono escolhe em [ideias de fontes](fontes_ideias.md). Itatiaia, Hoje em Dia e Metrópoles MG não permitem ou não têm caminho

## 11. Mundo

Regra: gastar o mínimo de tokens (só feeds, sem IA). Pode ser em inglês.

- [ ] **Imprensa internacional de referência**: o New York Times entrou em 20/12/2026, como fonte comum, separado por eixo e épico pelas etiquetas do próprio jornal ([ADR 0017](decisoes/0017-new-york-times.md)). O próximo é o The Guardian, pela API: falta o dono criar a chave gratuita. Reuters, Associated Press, Al Jazeera, Financial Times, The Economist e Harvard Business Review não permitem; a BBC permite com ressalvas ([levantamento](fontes_ideias.md#imprensa-internacional-20122026))
- [ ] **Grandes temas em discussão** na ONU, na União Europeia e nos Estados Unidos, além das notícias: agenda, resoluções, leis e grandes tratados
- [ ] **Inteligência artificial e tecnologia**: os grandes nomes da IA. Relevante "pra caramba"
- [ ] **Economia global**: indústrias em crescimento, grandes tratados e tendências em gestão de cidades
- [ ] **Mais blocos**: os países do Mercosul, a começar pela Argentina; União Africana (o RSS dela parou em 2025, e o da Africanews traz muito do resto do mundo); Ásia além da China
- [ ] **Painel de ações** das grandes empresas e **painel do PIB global** (a testar: API aberta do Banco Mundial ou do FMI)
- [ ] 🟢 **Cultura mais cheia**: outros indicados dos festivais e o histórico do Nobel de Literatura (a API que já usamos tem todos os anos). Cannes segue à mão, por causa dos termos
- [ ] **Outras ideias de cultura**: Booker, Pritzker; brasileiros e mineiros premiados ou em cartaz lá fora; patrimônio da Unesco, com a Pampulha; o que do mundo passa por BH (filmes, turnês, exposições)

## 12. Depois

- [ ] Página e link próprios para cada assunto; notas, seguir assuntos, avisos no Telegram
- [ ] Quem mexe ponteiro; oferta × demanda; gasto fora do padrão; comparação com outras cidades
- [ ] Eleições (TSE), Instagram, Radar Imobiliário, Estilo de vida
- [ ] Edição semanal, e o destaque semanal de leituras por épico (**C14**)

**Guardado para reaproveitar:** a agenda com um cabeçalho por dia ("11, sexta-feira, dezembro" aparece uma vez, e os eventos vêm embaixo). O dono gostou muito, mas preferiu manter o bilhete. Desenho em [cabecalho-por-dia.html](ideias/cabecalho-por-dia.html).

## 13. Portais parecidos: o que aproveitar

Pesquisa de 20/12/2026 (tudo **novo**). São ideias, não fontes: os dados que eles mostram vêm de órgãos públicos, e o Radar vai direto neles. Nada daqui tem data.

**[radarcivico.com.br](https://www.radarcivico.com.br)**: site de outra equipe, com o mesmo nome do nosso, que acompanha deputados federais e senadores. Código não encontrado

- [ ] 🟡 **Cota e presença dos parlamentares federais**, a começar pela bancada mineira. Entra na "Ficha do político" ([Política](#4-política)). Segundo a [metodologia deles](https://www.radarcivico.com.br/metodologia): cota da Câmara no arquivo anual (`camara.leg.br/cotas`), presença na API de dados abertos da Câmara, cota do Senado na API administrativa de lá. O Senado não publica presença por senador. Cuidado: quem assumiu no meio do ano não pode ser medido pelas sessões do ano inteiro. Testar as três portas com o nosso robô
- [ ] 🟢 **Página de metodologia**, em linguagem simples: de onde vem cada número, como é calculado, de quanto em quanto tempo atualiza e o que não dá para saber
- [ ] 🟢 **"—" quando falta o dado, nunca zero**, e, se a fonte falhar, o último valor com a data dele. Conferir se todo o site já faz assim
- [ ] Mais adiante: **comparar as posições do leitor com os votos** de cada parlamentar. Lá ainda é demonstração. Só com votos reais, e pede cuidado com o equilíbrio editorial

**[facrf/Radar_Civico](https://github.com/facrf/Radar_Civico)**: auditoria de dados públicos, de código aberto. A licença é a GPL-3.0: usar as ideias, não copiar o código sem decidir antes sobre a nossa licença

- [ ] 🔴 **Doador de campanha que vira fornecedor**: cruzar doações (TSE), sócios (Receita) e contratos (PNCP). Continua o "Quem recebe" ([Contas públicas](#5-contas-públicas)) e depende da decisão sobre o PNCP. Mostrar o fato e as datas, nunca a palavra "suspeito". Doador ou sócio que é cidadão comum não aparece (princípio 7)
- [ ] 🟡 **Quanto do dinheiro fica com poucos fornecedores**: a parte dos maiores no total pago por órgão

**[jmorenosites-ops/radar-civico](https://github.com/jmorenosites-ops/radar-civico)**: contas públicas e emendas. Sem licença: só inspiração

- [ ] 🟢 **Glossário do gasto público** ao lado dos gráficos: dotação, empenho, liquidação e pagamento são etapas diferentes, e dinheiro previsto não é dinheiro pago

**[CEVIU](https://ceviu.com.br)**: notícias de tecnologia, com uma editoria por tema

- [ ] 🟢 **Página "por que confiar"**: quem faz, como escolhe as fontes e como pedir correção. Pode ser uma só com a metodologia
- [ ] **Boletim por tema**, em que cada um assina só o épico que interessa. Fica para depois, como a edição semanal

## O que saiu da lista em 20/12/2026

Para ninguém procurar à toa:

- **Já estava feito, mas constava aberto**: Diário Oficial de BH (pela API, 15/12); Legislativo e Executivo em capítulos separados (gavetas da Política, 14/12); notícia, dado e evento separados nas três faixas (14/12); arco do sol e da lua na capa (15/12); cores do calendário, que viraram pílulas (12/12).
- **Resolvido de outro jeito**: a "Associação Aliança Verde" é a Aliança BH Verde, do Parque Linear Arrudas ([levantamento](ideias/rio-arruda.md)).
- **Desativado pelo dono**: marcar o eixo aberto no celular (20/12: nenhuma das três opções agradou); filtrar palavras em inglês no Em alta (20/12: pode ter inglês).
- **Descartado pelo dono**: pedir dados à Prefeitura por e-mail ou pela LAI (15/12: só pelo desenvolvimento); Oscar (11/12); guardar versões antigas do site (14/12).
