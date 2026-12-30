# Radar Cívico: módulo "Câmara e votos"

Dossiê de referências e instruções para a IA que desenvolve o código. Pesquisa e testes feitos em 30/12/2026.

---

## 0. Como usar este arquivo

Você é a IA que está construindo comigo o Radar Cívico. "Eu" aqui é o dono do projeto. Este arquivo complementa o briefing principal (`docs/briefing.md`): stack, princípios e modelo de dados continuam valendo. Se algo aqui conflitar com o que já existe no repositório, me avise antes de mudar.

**Antes de escrever código:**

1. Leia o repositório e me diga o que já existe de Câmara, vereadores, partidos e componentes de gráfico.
2. Leia este arquivo inteiro.
3. Me mostre um plano curto da Entrega 1 (seção 7) e as perguntas da seção 8 que ainda travam o trabalho. Cada pergunta tem uma resposta padrão: se eu não responder, siga com ela.

**Onde salvar:** este arquivo em `docs/modulo_camara_votos.md` e as imagens em `docs/referencias/`. Os três prints são de sites de terceiros e ficam fora do repositório, que é público: só a prova, feita por nós com dados do TSE, está em `docs/referencias/`.

| Imagem | O que mostra |
|---|---|
| `prova-mapa-votos-bh.png` | Mapa de BH gerado com a receita do Anexo A |
| `nexo-senado-eua.png` (print meu) | Cartão que aparece ao passar o mouse, no Nexo |
| `radar-voto-bh-hoje.png` (print meu) | Mapa de BH colorido por partido. **É a visão que eu quero** |
| `radar-voto-bh-distritos.png` (print meu) | O mesmo mapa com distritos. **Fora do escopo agora** |

---

## 1. O que eu quero

Entender, batendo o olho e passando o mouse, **quem ocupa a Câmara, como cada um vota e de que parte da cidade vieram os votos**. Primeiro Belo Horizonte. Os mesmos componentes devem servir depois para Assembleia, Câmara dos Deputados e Senado.

Prioridades:

1. **Base primeiro.** Componentes simples e sólidos. O refinamento visual vem depois.
2. **Hemiciclo interativo** no espírito do Flourish, feito por nós, em código.
3. **Formatação e interação** no padrão do Nexo.
4. **Mapa de votos de BH**: ver a cidade toda, escolher um candidato e ver onde ele foi votado, ou escolher uma região e ver em quem ela votou.
5. **Votação a votação**, como o Basômetro.

**Fora do escopo agora:** simular voto distrital. Pesquisas eleitorais e previsão de resultado também não entram, salvo se eu pedir.

---

## 2. Dossiê das referências

### 2.1 Resumo

| Referência | Peso | O que copiar | O que deixar de lado |
|---|---|---|---|
| [Nexo: eleições dos EUA 2026](https://www.nexojornal.com.br/grafico/2026/11/04/resultados-eua-eleicoes-2026-camara-senado) | Principal, para formato e interação | Cartão no hover, legenda que filtra, hachura para "mudou", troca mapa/quadrados | Fontes, marca e código deles |
| [Flourish: parliament chart](https://flourish.studio/visualisations/parliament-charts/) | Principal, para o hemiciclo | Cadeiras, linha de maioria, comparação animada entre eleições, tabela de resultado | A dependência da ferramenta |
| [Radar do Voto Distrital](https://radardovoto.com/voto-distrital) | Principal, para o mapa | Visão "Hoje": BH dividida em pequenas áreas, coloridas por partido | Os distritos simulados |
| [Basômetro](https://github.com/estadaoDados/basometro) (Estadão) | Alta | Bolinhas por apoio ao governo, linha do tempo, visão por votação | Código (licença AGPL-3.0) |
| [Nexo: Senado 2027](https://www.nexojornal.com.br/grafico/2026/10/05/bancadas-senado-2027) | Média: "bom início" | Hemiciclo + barras + fichas filtráveis | A formatação das fichas, que eu quero melhorar |
| [PolitPro](https://politpro.eu/en/germany) | Explorar | Somar partidos e ver se dá maioria; selo de variação | Pesquisas, bússola política, excesso de blocos |

### 2.2 Nexo, eleições dos EUA (observado na página)

**Não é Flourish.** As duas páginas do Nexo são SVG feito em código, sem iframe e sem nada do Flourish. Ou seja, o caminho "na mão" é o mesmo deles.

O que faz funcionar:

- **Coluna única estreita** (600 px no computador). Um gráfico por vez, com título, linha de apoio, legenda e gráfico, sempre nessa ordem.
- **Título com serifa em negrito** (cerca de 22 px) e **linha de apoio pequena, sem serifa, em maiúsculas**, dizendo a unidade: "cada quadrado é uma das 435 cadeiras".
- **Legenda em caixas coloridas grandes**, com o nome dentro da própria cor. Não é uma legenda de pontinhos.
- **Legenda e gráfico conversam nos dois sentidos.** Ao passar o mouse num estado, a categoria dele continua acesa na legenda e as outras caem para 30% de opacidade. O gráfico tem o efeito inverso: destacar uma categoria apaga as demais para 15%. Transição de 0,15 s.
- **Área ativa ganha contorno preto grosso.** A cor não muda.
- **Hachura diagonal = "mudou de partido".** Informação extra sem gastar outra cor.
- **Cinza-claro = sem dado ou sem eleição.** Nunca branco.
- **Placar acima do gráfico:** total de cada lado nas pontas e o marcador de maioria no meio, com um triângulo apontando para a cadeira decisiva.
- **Botão de troca "Mapa / Quadrados"** para o mesmo dado, porque mapa engana quando áreas grandes têm pouca gente.
- **Zoom com botões + e −**, sem sequestrar a rolagem da página.

**Anatomia do cartão no hover** (o detalhe de que mais gostei):

1. Nome do lugar com serifa e, à direita, uma **miniatura da silhueta** na cor do vencedor.
2. Linha cinza com o tipo de eleição.
3. Rosca pequena com a divisão dos votos e, ao lado, "VENCEU", nome, partido e o percentual em destaque.
4. Linha divisória e a lista de candidatos, com quadradinho de cor, nome, partido em cinza e percentual alinhado à direita.
5. Rodapé em cinza: quem ocupava o cargo antes.

### 2.3 Nexo, Senado 2027

- 81 círculos em 4 fileiras, com o número "81 cadeiras" no centro. **Anel preto em volta = eleito em 2026.**
- Uma dica escrita ao lado do gráfico: "passe o mouse na cadeira para ver quem é". Quero essa dica nos nossos.
- Barras por partido, com eleitos agora e quem já estava, total e diferença (+13, −2, =).
- Fichas com foto, número, nome, partido e votos; busca por nome e filtros de estado e partido, com contagem do resultado.

**O que melhorar nas fichas:** o fundo na cor cheia do partido pesa e prejudica a leitura, e nomes longos quebram no meio ("Republica-nos"). Proposta na seção 4, F2.

### 2.4 Flourish

Recursos do modelo de parlamento que quero reproduzir: número livre de cadeiras; ajuste do arco, do espaço interno e das fileiras; cor por partido; linha de maioria; tabela de resultado com variação; e comparação entre duas eleições, com animação das cadeiras que mudaram de mão.

Não usar o Flourish como dependência do site. Pode servir para rascunhar uma ideia rápida.

### 2.5 Radar do Voto Distrital

O simulador exige cadastro (nome, e-mail e WhatsApp). A análise abaixo usou meus prints e a metodologia pública. **Não automatize acesso nem copie dados de lá:** tudo vem do TSE, e a receita está no Anexo A.

- **Correção importante de nome:** as pequenas áreas do mapa **não são zonas eleitorais**. BH tem só 18 zonas. São **locais de votação** (escolas): 439 em 2024. A cor é o partido mais votado em cada um.
- O formato das áreas indica polígonos de proximidade (Voronoi): cada ponto da cidade pertence à escola mais próxima. É uma dedução pelo desenho, porque a metodologia deles não diz. O teste do Anexo A chegou a um mapa muito parecido.
- Bom: rótulo claro de "simulação", busca de candidato, estado da tela guardado na URL (dá para compartilhar).
- Ruim: a cor cheia sugere domínio onde a disputa foi apertada (ver F3).

### 2.6 Basômetro

Descrição da versão original, pelo repositório público. O site atual não pôde ser aberto na pesquisa: se precisar de um detalhe da versão nova, me peça um print.

- Cada parlamentar é uma **bolinha na cor do partido**. Quanto mais alta, maior a taxa de apoio ao governo.
- Partidos lado a lado, ordenados pelo apoio.
- **Taxa** = votos com o governo ÷ votos dados no período. Ficam de fora as votações em que o governo não orientou e os votos do presidente da Casa.
- **Linha do tempo** com início e fim, e **play** que anima o movimento.
- **Controle vertical** que define o corte ("90% ou mais") e atualiza a frase do topo: "Em 98 votações, 239 deputados votaram com o governo em 90% das vezes ou mais".
- **Duas abas:** por bancada e **por votação**, que é a de que mais gosto.

### 2.7 PolitPro

Vi pouco. O que parece útil: clicar em partidos, somar as cadeiras e saber na hora se há maioria, com o quanto falta. No meu teste, o link da calculadora de coalizões redirecionou para a página do país.

---

## 3. Linguagem visual e de interação

Vale para todos os gráficos do módulo. Construa isto primeiro, como componentes reutilizáveis.

**Tipografia.** Título com serifa, texto e números sem serifa, com algarismos tabulares. As fontes do Nexo (Sentinel e Gotham) são comerciais: use livres, por exemplo *Source Serif 4* + *Figtree*, salvo se o site já tiver as dele.

**Cores de partido.** Uma tabela única no banco e nunca cor fixa no componente. Ponto de partida, próximo do que o Nexo usa:

| Partido | Cor | Partido | Cor |
|---|---|---|---|
| PL | `#234375` | PSB | `#f29c3d` |
| PT | `#ba1818` | Novo | `#ea6e1b` |
| MDB | `#f7c906` | PSDB | `#0f92f4` |
| PP | `#00aef2` | Podemos | `#43ac65` |
| Republicanos | `#44bcb9` | PDT | `#d35b64` |
| PSD | `#a0ddf2` | Rede | `#4c9e8f` |
| União | `#026e9e` | Sem partido / sem dado | `#c4c4c4` |

Faltam PSOL, PCdoB, PV, PRD, Solidariedade, Avante, Mobiliza e DC. A Câmara de BH tem 18 partidos, e **ninguém distingue 18 cores**: a cor nunca pode ser a única pista. Sempre mostre a sigla no cartão, na lista ou no destaque. PP, PSD, PSDB e União são quatro azuis: teste vizinhança no mapa e ajuste. No teste do Anexo A, o PSD precisou de outra cor.

**Componentes-base:**

| Componente | Comportamento |
|---|---|
| `CartaoDado` | Cartão do hover com a anatomia da seção 2.2. Segue o cursor sem sair da tela. No celular vira painel fixo embaixo, aberto por toque |
| `LegendaAtiva` | Caixas coloridas; hover destaca, clique fixa o filtro, segundo clique solta |
| `Placar` | Totais nas pontas e marcador de maioria no meio |
| `BarrasPartido` | Barra horizontal, total e variação |
| `Alternar` | Troca de visão do mesmo dado (mapa/quadrados, partido/bloco) |
| `Fonte` | Fonte, data do dado e observação de método, sempre no pé |

**Regras de interação:**

- Hover mostra, clique fixa, `Esc` limpa. Nada essencial só no hover.
- O estado (eleição, candidato, região, votação) fica na URL, para eu mandar o link a um amigo.
- Funciona por teclado, tem texto alternativo e tabela equivalente. Respeita `prefers-reduced-motion`.
- Animações de até 600 ms e só quando explicam uma mudança.

---

## 4. Funcionalidades

### F1. Hemiciclo da Câmara de BH

**Referências:** Flourish, Nexo Senado.

- 41 cadeiras, uma por vereador em exercício. Cálculo das posições no Anexo C.
- **Agrupar por:** bloco oficial (padrão), partido ou taxa de apoio ao governo. As cadeiras se movem até o novo lugar.
- Hover abre o cartão: foto, nome, partido, bloco, votos em 2024 e taxa de apoio. Clique leva à página do vereador.
- Anel em volta para uma condição escolhida: "suplente que assumiu", "mudou de partido desde a eleição", "mulheres".
- **Comparar** eleitos em 2024 com a composição atual, com hachura em quem mudou de partido e transição animada.
- **Montador de maioria** (inspirado no PolitPro): clico em partidos, blocos ou vereadores e vejo a soma. Marcas em **21** (maioria absoluta) e **28** (dois terços). Texto: "faltam 4 votos".

**Pronto quando:** as cadeiras somam 41; a comparação mostra corretamente trocas e suplentes; o componente aceita 77, 81 e 513 cadeiras sem mudar o código.

### F2. Fichas dos vereadores

**Referência:** Nexo Senado, com formatação melhor.

- Fundo branco. A cor do partido entra só numa faixa fina e na etiqueta da sigla.
- Foto do mesmo tamanho para todos, nome em até duas linhas, partido e bloco, votos em 2024, taxa de apoio com barra pequena.
- Busca por nome, filtro por partido e bloco, ordenação por votos, nome ou apoio. Mostrar "12 vereadores nesta seleção".
- Selecionar uma ficha destaca a cadeira no hemiciclo e vice-versa.

### F3. Mapa de votos de BH

**Referência:** Radar do Voto, visão "Hoje". É a visão que eu mais quero.

A unidade é a **célula**: um ou mais locais de votação no mesmo ponto e a área mais próxima deles. São 436 em 2024.

**Três modos:**

1. **Cidade.** Cor = partido mais votado na célula. **Intensidade = fatia desse partido.** Isso é obrigatório: em 2024, para vereador, a fatia mediana do partido líder foi de só **17,8%** (de 9,7% a 59%). Com cor cheia, o mapa mente.
2. **Candidato.** Busco um nome e vejo a porcentagem dele em cada célula, numa escala de uma cor só. Ao lado: total de votos, 10 locais onde foi mais votado, votos por regional e quanto da votação vem dos 10% de locais mais fortes (base concentrada ou espalhada).
3. **Região.** Clico numa ou mais células, num bairro ou numa regional. O painel mostra os candidatos e partidos mais votados ali e a comparação com a cidade: "teve 2,3 vezes a média de BH".

**Controles:** eleição e cargo; turno; partido ou candidato; contorno de regionais e bairros por cima; alternar entre mapa e **círculos proporcionais ao eleitorado**, pelo mesmo motivo do "Quadrados" do Nexo.

**Cartão da célula:** escola(s), bairro, eleitores, comparecimento, 5 mais votados com barra, brancos e nulos, e a silhueta da célula.

**Textos fixos no pé:**

- "Mostra onde as pessoas votam, não onde moram. As áreas são aproximadas pela escola mais próxima e não têm valor oficial."
- Não mostrar resultado por seção. A menor unidade é o local de votação.

**Pronto quando:** os números de controle da seção 5.3 batem; trocar de candidato leva menos de 200 ms; funciona no celular.

### F4. Votação a votação

**Referência:** Basômetro.

**Tela A, uma votação.** Hemiciclo colorido por voto (sim, não, abstenção, não votou, presidência), placar com a marca do quórum exigido, resumo do projeto em linguagem simples, link do documento oficial e lista de quem votou diferente da maioria do próprio partido.

**Tela B, o conjunto.** Bolinhas por partido, com altura igual à taxa de apoio; período ajustável; play; controle de corte; frase dinâmica no topo.

**Como medir "governo" em BH.** O relatório da Câmara não traz orientação de bancada. Proposta: comparar com o voto do **líder de governo**, cargo que a Câmara publica (em 30/12/2026, Bruno Miranda, do PDT). Regras:

- Guardar quem era líder em cada data.
- Ignorar votações em que o líder não votou e os votos de quem presidia.
- Mostrar sempre o número de votações da conta e exigir um mínimo (sugestão: 20) antes de exibir a taxa.
- Chamar de "concordância com o líder de governo", não de "governismo".

**Extra que não depende de governo:** matriz de concordância entre vereadores, ou seja, em quantas votações cada par votou igual. Revela grupos reais além dos partidos.

**Pronto quando:** toda votação publicada tem a soma conferida com o total do documento oficial; as que não batem ficam numa fila de revisão, fora do site.

### F5. Página do vereador, juntando tudo

Mapa de onde veio o voto (F3, modo candidato), histórico de votações (F4), concordância com o líder e com o partido, projetos e presença. É a página que eu mandaria para um amigo.

### Depois

Câmara dos Deputados e Senado com os mesmos componentes; comparar 2020 e 2024; comparar dois candidatos no mesmo mapa; cruzar com renda e população por bairro.

---

## 5. Dados

### 5.1 Fontes verificadas em 30/12/2026

| Dado | Fonte | Situação |
|---|---|---|
| Votos por seção, 2024 | `https://cdn.tse.jus.br/estatistica/sead/odsele/votacao_secao/votacao_secao_2024_MG.zip` | Testado. 201 MB; o CSV tem 1,1 GB |
| Votos por seção, 2026 (MG) | mesma pasta, `votacao_secao_2026_MG.zip` | Colunas conferidas |
| Votos para presidente, 2026 | mesma pasta, `votacao_secao_2026_BR.zip` | Existe; conteúdo não aberto |
| Locais de votação com coordenadas | `.../odsele/eleitorado_locais_votacao/eleitorado_local_votacao_2024.zip` e `_2026.zip` | Testado |
| Candidatos, partido e situação | `.../odsele/consulta_cand/consulta_cand_2024.zip` e `_2026.zip` | 2024 testado |
| Limite de BH | `https://servicodados.ibge.gov.br/api/v3/malhas/municipios/3106200?formato=application/vnd.geo+json&qualidade=maxima` | Testado |
| Bairros | [bairro-popular, PBH](https://ckan.pbh.gov.br/dataset/bairro-popular) (493 polígonos) | Consultado |
| Regionais | [regiao-administrativa, PBH](https://ckan.pbh.gov.br/dataset/regiao-administrativa) (10, com o Hipercentro) | Consultado |
| População por bairro, 2022 | [PBH](https://ckan.pbh.gov.br/dataset/populacao-e-domicilio-por-bairro-2022) | Existe; não aberto |
| Blocos, bancadas e lideranças | [CMBH](https://www.cmbh.mg.gov.br/vereadores/bancadasblocos) | Lido: 41 nomes |
| Projetos e votações de BH | `https://www.cmbh.mg.gov.br/atividade-legislativa/pesquisar-proposicoes/projeto-de-lei/69/2025` | Testado com este projeto |
| Votações da Câmara dos Deputados | API `https://dadosabertos.camara.leg.br/api/v2/votacoes/{id}/votos` e `/orientacoes`; em lote, `/arquivos/votacoesVotos/csv/votacoesVotos-2026.csv` | Testado; traz a orientação do Governo |
| Votações do Senado | `https://legis.senado.leg.br/dadosabertos/votacao?dataInicio=AAAA-MM-DD&dataFim=AAAA-MM-DD` | Testado; votos já vêm na resposta |

### 5.2 Armadilhas encontradas

**TSE**

- Arquivos em Latin-1, separados por `;`. O código de BH é `41238`, diferente do IBGE.
- O arquivo de locais repete cada seção por turno. Sem filtrar, tudo dobra.
- Coordenadas com **ponto em 2024 e vírgula em 2026**. Coordenada ausente vem como `-1`.
- Em 2024, **10 locais de BH (56.066 eleitores) estão sem coordenada**. Os 10 existem em 2026 com a mesma escola e a mesma chave: complete por lá.
- 4 locais caem fora do limite da cidade, por até 515 m. Puxe para dentro.
- `NM_VOTAVEL` traz o nome civil. Para o nome de urna, junte por `SQ_CANDIDATO` com o arquivo de candidatos.
- `95` é voto em branco e `96` é nulo. Número com 2 dígitos é voto de legenda. Os 2 primeiros dígitos são o partido.
- Partido da eleição ≠ partido de hoje. Guarde os dois.
- Comparecimento por local = soma de todos os votos do cargo, com brancos e nulos.

**Prefeitura**

- Use **bairro-popular**, não bairro-oficial. No oficial não existe "Santo Antônio", e aparecem nomes como "São Francisco, Terceira Seção".
- As geometrias vêm em texto WKT, em metros. O teste com SIRGAS 2000 / UTM 23S (EPSG:31983) encaixou os 436 pontos nas 10 regionais.
- Há mais bairros (493) do que pontos de votação (436). Vários bairros não têm urna: mostre a escola mais próxima e avise.
- O servidor recusou acesso direto por script no teste (erro 403), mas abriu no navegador. Baixe uma vez, guarde a cópia com data e não dependa dele no dia a dia. Se bloquear, me peça o arquivo.

**Câmara de BH**

- O `robots.txt` pede **10 segundos entre acessos**. Respeite.
- Não achei API. A página do projeto lista os documentos, e o de votação tem o título iniciado por **"Decisão e ocorrências"**.
- É um PDF com nome, partido, voto e horário de cada vereador, e totais no fim.
- **Alguns PDFs são digitalizados, com a camada de texto de cabeça para baixo.** Leia sempre pela imagem, com OCR (Anexo B).
- O OCR erra siglas ("RT", "RL"). Use o nome para achar o vereador na nossa base e ignore o partido lido.
- Desde abril de 2023, as votações em plenário são [todas nominais](https://www.itatiaia.com.br/politica/camara-de-bh-acaba-com-as-votacoes-simbolicas-analises-vao-ser-exclusivamente-nominais/). Antes disso há lacunas.
- A composição muda: entre maio e dezembro de 2026 já aparecem nomes diferentes. Vereador, partido, bloco e liderança precisam de **data de início e fim**.

### 5.3 Números de controle

Use em teste automático. Se não baterem, pare e me avise. O TSE pode reprocessar arquivos, então diferenças pequenas pedem conferência, não ajuste forçado.

| Vereador em BH, 1º turno de 2024 | Valor |
|---|---|
| Zonas / seções / locais / células | 18 / 4.859 / 439 / 436 |
| Eleitores | 1.992.984 |
| Votos válidos / brancos / nulos | 1.207.970 / 114.946 / 81.369 |
| Eleitos | 41 |
| Mais votados | Pablo Almeida 39.960; Professora Marli 23.773; Iza Lourença 21.485 |
| Células lideradas por PL / PSD / Novo | 169 / 39 / 29 |
| Locais no Santo Antônio (campo de bairro do TSE) | 4 escolas, 14.992 eleitores |

| Outros | Valor |
|---|---|
| Locais / seções / eleitores de BH em 2026 | 446 / 5.059 / 1.961.282 |
| PL 69/2025, art. 2º destacado (08/05/2026) | 4 sim, 33 não |
| PL 69/2025, 2º turno (10/12/2026) | 39 sim, 0 não, 1 abstenção |

---

## 6. Arquitetura

Encaixe no que já foi decidido: Python com `uv`, GitHub Actions, Supabase no esquema `civico`, site em Astro no Cloudflare Pages.

- **Gráficos em SVG**, como ilhas interativas do Astro. Use só os módulos necessários do D3 (`d3-scale`, `d3-geo`, `d3-force`). Sem biblioteca de gráfico pronta e sem mapa de fundo na primeira versão.
- **Eleição é dado parado.** Rode a receita uma vez por eleição, por disparo manual, e publique JSON estático. No teste, vereador 2024 inteiro ficou em 26 KB (células) + 313 KB (votos), compactados.
- **CSV bruto não entra no repositório.** Baixe no workflow, processe e descarte.
- **Votações da CMBH:** conector diário e educado, que procura só projetos com movimentação nova. O PDF original vai para o Storage.
- Isto antecipa o TSE, que estava na Fase 3. Registre num ADR.

**Tabelas novas, ligadas a `ator`:**

| Tabela | Campos principais |
|---|---|
| `partido` | sigla, nome, número, cor, cor_texto |
| `mandato` | ator_id, casa, inicio, fim, titular ou suplente, sq_candidato |
| `filiacao`, `bloco_membro`, `lideranca` | ator_id, partido / bloco / tipo, inicio, fim |
| `votacao` | casa, data, materia, item_id, turno, quorum, resultado, totais, url_documento, status (`conferida`, `revisar`) |
| `voto` | votacao_id, ator_id, voto, horario |
| `local_votacao` | ano, zona, numero, nome, bairro, lat, lon, eleitores, celula_id |
| `celula` | ano, geometria, regional, bairro_popular |
| `resultado_celula` | celula_id, cargo, turno, sq_candidato ou partido, votos |

---

## 7. Ordem de entrega

Um PR por item. Pare ao fim de cada entrega e me mostre funcionando.

**Entrega 1, base visual**
1. Tabela `partido`, composição atual da Câmara e histórico (`mandato`, `filiacao`, `bloco_membro`, `lideranca`).
2. `CartaoDado`, `LegendaAtiva`, `Placar` e `Fonte`, numa página de demonstração.
3. F1 sem comparação e sem montador.

**Entrega 2, mapa**
4. Receita do Anexo A no pipeline, com os números de controle como teste.
5. F3, modo Cidade; depois Candidato; depois Região.

**Entrega 3, votações**
6. Conector da CMBH + leitura do PDF + fila de revisão, começando por 10 votações.
7. F4, tela A. A tela B só quando houver pelo menos 20 votações conferidas.

**Entrega 4, acabamento**
8. F2, comparação e montador da F1, F5.

---

## 8. Perguntas para mim

| # | Pergunta | Padrão se eu não responder |
|---|---|---|
| 1 | Votação a votação começa por BH ou pela Câmara dos Deputados, que tem API pronta? | BH. Use dados federais só para testar o componente |
| 2 | Posso chamar de "concordância com o líder de governo"? | Sim |
| 3 | Qual ordem das cadeiras no hemiciclo? | Por bloco oficial, do maior para o menor, sem eixo esquerda-direita |
| 4 | Quais eleições entram no mapa e em que ordem? | Vereador 2024, prefeito 2024, depois 2026 |
| 5 | Células por proximidade ou bairros como unidade visual? | Células, com bairro e regional como contorno |
| 6 | A paleta de partidos pode seguir a do Nexo com ajustes? | Sim |
| 7 | O módulo é público desde o início? | Sim, como o resto do site; anotações ficam privadas |

Faça novas perguntas quando a resposta mudar o que você vai construir. Traga uma recomendação junto.

---

## 9. Regras de rigor

1. **Mesmo tratamento para todos.** Mesmos campos, mesma escala e mesma ordem de critérios para qualquer partido ou pessoa. Nada de adjetivo nem de eixo ideológico inventado.
2. **Todo número tem fonte, data e link** para o documento original.
3. **Não publicar o que não confere.** Votação sem soma batida fica na fila de revisão.
4. **Voto é secreto.** Mostrar só dados agregados por local. Frases como "quem mora aqui votou em X" são proibidas: use "neste local de votação".
5. **Ausência não é posição.** "Não votou" tem categoria própria e não conta como contra.
6. **Reproduzir a ideia, não o código.** Nada de copiar código, fontes, textos ou dados das referências. O Basômetro é AGPL-3.0.
7. **Teste de utilidade do Radar:** a tela mostra quem decide, quem ganha ou quem paga? Se não, corte.

---

## Anexo A. Receita do mapa de BH (Python, testada)

Gera `celulas.geojson` e `votos.json`. Rodou em 30/12/2026 e bateu com os números da seção 5.3. Adapte ao padrão do repositório.

```python
"""Gera celulas.geojson e votos.json do mapa de BH. Uso: python mapa_bh.py <pasta_dados> <pasta_saida>
Requer: pandas shapely>=2 pyproj. Na pasta de dados:
  eleitorado_local_votacao_2024.csv, eleitorado_local_votacao_2026_MG.csv,
  votacao_secao_2024_MG.csv, consulta_cand_2024_MG.csv, bh_ibge.geojson"""

import json, sys
from pathlib import Path
import pandas as pd
from pyproj import Transformer
from shapely.geometry import MultiPoint, Point, mapping, shape
from shapely.ops import nearest_points, transform, voronoi_diagram
from shapely.strtree import STRtree

ENT, SAI = Path(sys.argv[1]), Path(sys.argv[2])
BH = "41238"  # codigo do TSE (o do IBGE e 3106200)
CHAVE = ["NR_ZONA", "NR_LOCAL_VOTACAO"]
ida = Transformer.from_crs(4674, 31983, always_xy=True).transform
volta = Transformer.from_crs(31983, 4674, always_xy=True).transform


def ler(nome, cols):
    pedacos = pd.read_csv(
        ENT / nome, sep=";", encoding="latin1", dtype=str, usecols=cols, chunksize=300_000
    )
    return pd.concat(p[p.CD_MUNICIPIO.str.lstrip("0") == BH] for p in pedacos)


def locais(nome):
    d = ler(
        nome,
        [
            "CD_MUNICIPIO",
            "NR_TURNO",
            *CHAVE,
            "NM_LOCAL_VOTACAO",
            "NM_BAIRRO",
            "NR_LATITUDE",
            "NR_LONGITUDE",
            "QT_ELEITOR_SECAO",
        ],
    )
    d = d[d.NR_TURNO == "1"].copy()  # sem isto, tudo sai duplicado
    d["QT_ELEITOR_SECAO"] = d.QT_ELEITOR_SECAO.astype(int)
    g = (
        d.groupby(CHAVE)
        .agg(
            nome=("NM_LOCAL_VOTACAO", "first"),
            bairro=("NM_BAIRRO", "first"),
            lat=("NR_LATITUDE", "first"),
            lon=("NR_LONGITUDE", "first"),
            eleitores=("QT_ELEITOR_SECAO", "sum"),
        )
        .reset_index()
    )
    for c in ("lat", "lon"):  # 2024 usa ponto, 2026 usa virgula
        g[c] = g[c].str.replace(",", ".").astype(float)
    return g


limite = (
    transform(ida, shape(json.load(open(ENT / "bh_ibge.geojson"))["features"][0]["geometry"]))
    .buffer(0)
    .simplify(8)
)
L, L26 = locais("eleitorado_local_votacao_2024.csv"), locais("eleitorado_local_votacao_2026_MG.csv")

# 1) coordenada ausente vem como -1: completa com 2026, so se a escola for a mesma
ref = L26.set_index([*CHAVE, "nome"])[["lat", "lon"]]
for i in L.index[L.lat == -1]:
    k = (L.at[i, "NR_ZONA"], L.at[i, "NR_LOCAL_VOTACAO"], L.at[i, "nome"])
    if k in ref.index:
        L.loc[i, ["lat", "lon"]] = ref.loc[k].values
assert (L.lat != -1).all(), "ha local sem coordenada: resolver a mao"

# 2) projeta e puxa para dentro do limite quem caiu fora por erro de coordenada
pts = [Point(ida(o, a)) for o, a in zip(L.lon, L.lat)]
dentro = limite.buffer(-30)
pts = [p if limite.contains(p) else nearest_points(dentro, p)[0] for p in pts]
L["x"], L["y"] = [round(p.x, 1) for p in pts], [round(p.y, 1) for p in pts]

# 3) locais no mesmo ponto viram uma celula so; Voronoi recortado no limite
L["celula"] = L.groupby(["x", "y"]).ngroup()
P = L.groupby("celula").agg(
    x=("x", "first"),
    y=("y", "first"),
    eleitores=("eleitores", "sum"),
    locais=("nome", list),
    bairro=("bairro", "first"),
)
V = list(voronoi_diagram(MultiPoint(list(zip(P.x, P.y))), envelope=limite.buffer(5000)).geoms)
arv, geo = STRtree(V), {}
for c, r in P.iterrows():
    p = Point(r.x, r.y)
    geo[c] = next(V[j] for j in arv.query(p) if V[j].contains(p)).intersection(limite)
assert abs(sum(g.area for g in geo.values()) / limite.area - 1) < 1e-6


def lonlat(g):  # volta para graus, com 5 casas (cerca de 1 m)
    g = mapping(transform(volta, g))
    arred = lambda c: (
        [round(c[0], 5), round(c[1], 5)] if isinstance(c[0], float) else [arred(k) for k in c]
    )
    return {"type": g["type"], "coordinates": arred(g["coordinates"])}


feats = [
    {
        "type": "Feature",
        "id": int(c),
        "geometry": lonlat(geo[c]),
        "properties": {"locais": r.locais, "bairro": r.bairro, "eleitores": int(r.eleitores)},
    }
    for c, r in P.iterrows()
]
SAI.mkdir(parents=True, exist_ok=True)
json.dump(
    {"type": "FeatureCollection", "features": feats},
    open(SAI / "celulas.geojson", "w"),
    ensure_ascii=False,
)

# 4) votos por celula: chave zona + local
v = ler(
    "votacao_secao_2024_MG.csv",
    ["CD_MUNICIPIO", "NR_TURNO", "DS_CARGO", *CHAVE, "NR_VOTAVEL", "QT_VOTOS", "SQ_CANDIDATO"],
)
v = v[(v.NR_TURNO == "1") & (v.DS_CARGO == "Vereador")].copy()
v["q"] = v.QT_VOTOS.astype(int)
n = len(v)
v = v.merge(L[[*CHAVE, "celula"]], on=CHAVE, how="left")
assert len(v) == n and v.celula.notna().all()
val = v[~v.NR_VOTAVEL.isin(["95", "96"])].copy()  # 95 = branco, 96 = nulo
val["partido"] = val.NR_VOTAVEL.str[:2]  # inclui voto de legenda
cand = pd.read_csv(ENT / "consulta_cand_2024_MG.csv", sep=";", encoding="latin1", dtype=str)
cand = (
    cand[(cand.SG_UE.str.lstrip("0") == BH) & (cand.DS_CARGO.str.upper() == "VEREADOR")]
    .drop_duplicates("SQ_CANDIDATO")
    .set_index("SQ_CANDIDATO")
)
sigla = cand.drop_duplicates("NR_PARTIDO").set_index("NR_PARTIDO").SG_PARTIDO.to_dict()
nom = val[val.NR_VOTAVEL.str.len() == 5].groupby(["SQ_CANDIDATO", "celula"]).q.sum()
saida = {
    "validos": val.groupby("celula").q.sum().tolist(),
    "partidos": {
        sigla.get(p, p): [[int(c), int(q)] for c, q in g.groupby("celula").q.sum().items()]
        for p, g in val.groupby("partido")
    },
    "candidatos": {
        s: {
            "nome": cand.NM_URNA_CANDIDATO.get(s),
            "partido": cand.SG_PARTIDO.get(s),
            "situacao": cand.DS_SIT_TOT_TURNO.get(s),
            "votos": [[int(c), int(q)] for (_, c), q in g.items()],
        }
        for s, g in nom.groupby(level=0)
    },
}
json.dump(saida, open(SAI / "votos.json", "w"), ensure_ascii=False, separators=(",", ":"))
tp = val.pivot_table(index="celula", columns="partido", values="q", aggfunc="sum", fill_value=0)
print(
    "locais",
    len(L),
    "| celulas",
    len(P),
    "| eleitores",
    int(L.eleitores.sum()),
    "| validos",
    int(val.q.sum()),
    "| eleitos",
    int(cand.DS_SIT_TOT_TURNO.fillna("").str.startswith("ELEITO").sum()),
    "| fatia mediana do lider %.1f%%" % ((tp.max(axis=1) / tp.sum(axis=1)).median() * 100),
)
```

## Anexo B. Leitura do relatório de votação da CMBH (Python, testada)

Testado em 3 votações do PL 69/2025, uma delas em PDF digitalizado. As 41 linhas foram lidas nas três. Duas conferiram com o total; a outra caiu em `REVISAR` porque o OCR não leu um dos totais, embora os votos estivessem certos. É o comportamento desejado: na dúvida, revisar.

```python
"""Le o relatorio de votacao da CMBH (PDF). Requer poppler (pdftoppm) e tesseract-ocr-por.
Uso: python votacao_cmbh.py relatorio.pdf"""

import collections, re, subprocess, sys, tempfile
from pathlib import Path

LINHA = re.compile(
    r"^\s*\S{1,3}\s+([A-ZÀ-Ý][\wÀ-ÿ.'’ ]+?)\s+(\S+)\s+(N[ãa]o\s+Vot\w+|Presid\w+|Absten\w+|N[ãa]o|Sim)\b",
    re.I,
)


def ocr(pdf):  # sempre pela imagem: ha PDF com a camada de texto de cabeca para baixo
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png", pdf, f"{t}/p"], check=True)
        for f in sorted(Path(t).glob("p*.png")):
            yield subprocess.run(
                ["tesseract", str(f), "-", "-l", "por", "--psm", "6"],
                capture_output=True,
                text=True,
            ).stdout


def normaliza(v):
    v = v.lower()
    return (
        "nao_votou"
        if "vot" in v
        else "presidencia"
        if v.startswith("presid")
        else "abstencao"
        if v.startswith("abst")
        else "sim"
        if v == "sim"
        else "nao"
    )


for pag in ocr(sys.argv[1]):
    if "Nome do Parlamentar" not in pag:
        continue
    votos = [(m[1].strip(), m[2], normaliza(m[3])) for m in map(LINHA.match, pag.splitlines()) if m]
    c = collections.Counter(v for *_, v in votos)
    tot = re.search(r"Totais.*?\n\s*(.+)", pag)
    nums = [int(x) for x in re.findall(r"\d+", (tot[1] if tot else "").replace("O", "0"))]
    contado = c["sim"] + c["nao"] + c["abstencao"]
    ok = bool(nums) and nums[0] == c["sim"] and nums[1] == c["nao"] and nums[-1] == contado
    print(
        re.search(r"Mat[ée]ria\s*:\s*(.+)", pag)[1],
        "|",
        len(votos),
        "linhas |",
        dict(c),
        "| totais do PDF",
        nums,
        "|",
        "CONFERE" if ok else "REVISAR",
    )
```

## Anexo C. Posição das cadeiras (JavaScript, testada com 41, 77, 81 e 513)

```js
// Distribui n cadeiras em semicírculo. Devolve na ordem esquerda → direita,
// então basta atribuir as cadeiras aos grupos já ordenados (bloco, partido, nome).
export function hemiciclo(n, { filas, rInt = 0.45, rExt = 1 } = {}) {
  filas ??= Math.max(2, Math.round(Math.sqrt(n / 5)));
  const raios = Array.from({ length: filas }, (_, i) => rInt + ((rExt - rInt) * i) / (filas - 1));
  const soma = raios.reduce((a, b) => a + b, 0);
  const porFila = raios.map((r) => Math.floor((n * r) / soma));
  for (let i = filas - 1; porFila.reduce((a, b) => a + b, 0) < n; i = (i - 1 + filas) % filas) porFila[i]++;
  return raios
    .flatMap((r, fila) => Array.from({ length: porFila[fila] }, (_, k) => {
      const t = porFila[fila] === 1 ? 0.5 : k / (porFila[fila] - 1);
      const ang = Math.PI * (1 - t);
      return { fila, ang, x: r * Math.cos(ang), y: -r * Math.sin(ang) };
    }))
    .sort((a, b) => b.ang - a.ang || a.fila - b.fila)
    .map((c, i) => ({ ...c, i }));
}
```
