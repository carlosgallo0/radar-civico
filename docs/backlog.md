# Backlog

A ordem de trabalho, revista em 10/12/2026 a partir dos comentários do dono do projeto sobre o site. O [briefing](briefing.md) continua valendo para princípios e critérios.

**A ideia que organiza tudo:** cada item do Radar tem um **eixo** (Política; Economia, espaço e vida; Cultura) e uma **instância** (BH+, Minas, Brasil, Mundo). O eixo é a faixa e tem cor própria; a instância nunca usa cor. BH+ é a cidade com o entorno, sem instância separada. O Mundo fica por último.

A edição semanal **não** é prioridade. O que importa é a ferramenta trazer a informação na forma certa.

## Pacote fácil

Pedidos de 10/12/2026 que não dependem de nenhuma decisão do dono, em duas ondas.

**Primeira onda (feita):** capa com o subtítulo novo, "Mostrar menos", agenda em dois feeds, ordem dos tipos e cinema em duas colunas.

**Segunda onda, na sequência:**

1. [ ] **Previsão do tempo** de BH na capa, hoje e os próximos 4 dias (seção 1)
2. [ ] **Calendário que avança** para os próximos meses (seção 2)
3. [ ] **Filtro "quem propõe"** com comissões primeiro e deputados por partido (seção 3)
4. [ ] **Filtro de fontes em grupos** (seção 1)

## Depois do pacote

1. Mapa de BH na cultura (seção 2)
2. Painel de números e obras públicas na economia (seção 4)
3. Câmara de BH: projetos, votações e fichas (seção 3)
4. Estrela e link pessoal (seção 5)

## Para conversar

Pontos que dependem de uma decisão do dono. Os três primeiros são prioridade, nesta ordem (10/12/2026).

### Prioridade 1: Brazil Journal e Metro Quadrado

- [ ] **Pedir autorização por escrito.** Os termos de uso dos dois sites proíbem a coleta automática sem consentimento expresso, embora o robots.txt permita. Sem a resposta, o conector não é ligado (princípio 3)
- [ ] Com a autorização, o conector é simples: o Brazil Journal tem RSS (15 últimas notícias) e o Metro Quadrado, sitemap de notícias (48 horas). Guardar só título, linha fina, link e data
- [ ] Enquanto isso, o capítulo de mercado imobiliário (seção 4) pode começar com as fontes atuais

### Prioridade 2: capítulo do Executivo

Vem depois das leis, na faixa de Política. O formato ainda está em discussão. Fontes testadas em 10/12/2026:

| Fonte | O que traz | Situação |
|---|---|---|
| Notícias da Prefeitura | O que a Prefeitura anuncia, por tema | Pronta para usar: o tema Governo tem RSS (10 últimas). Falta achar o dos outros temas |
| Obras públicas (dados abertos da PBH) | Cada obra e a situação: licitação, execução, concluída | Pronta para usar: CSV mensal, licença aberta. Serve também à seção 4 |
| Agência Minas | O que o governo de Minas anuncia | Já é coletada; falta separar o que é do Executivo |
| Agenda de autoridades da PBH | Compromissos do prefeito e dos secretários | A verificar: usa agendas públicas do Google; a do vice-prefeito aparece, a do prefeito não foi encontrada |
| Diário Oficial de BH | Decretos, nomeações, licitações | Difícil: o site depende de JavaScript, e o serviço de dados recusa a leitura automática. Testar o Querido Diário |
| Dados abertos e diário de Minas | Decretos e dados do Estado | Difícil: o portal de dados recusa a leitura automática, e o diário falhou no certificado de segurança |

- [ ] Decidir o recorte: só o que muda a cidade (obras, decretos, programas) ou também agenda e nomeações
- [ ] Decidir se começa por BH (sugestão) ou por Minas

### Prioridade 3: cultura no mundo

O dono gostou de **Nobel, Oscar e Cannes**.

- [ ] **Nobel**: pronto para usar. Dados oficiais livres (CC0) e RSS em inglês
- [ ] **Cannes**: o robots.txt permite, mas não há RSS funcionando; seria preciso ler a página de notícias, em inglês ou francês. Ler os termos de uso antes
- [ ] **Oscar**: o site oficial recusa a leitura automática. Saída: notícias em português das fontes que já temos
- [ ] Sugestão de formato: um quadro de prêmios do ano (quem ganhou e a data do próximo), com as notícias embaixo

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
- [ ] Confirmar que a coleta dispara sozinha a cada 3 horas. Se o GitHub continuar sem disparar, chamar a coleta de fora (Cloudflare ou Supabase)
- [x] Botão discreto de modo claro e escuro
- [x] Foto na cor do eixo (rosa, azul, amarelo) na notícia principal: 22 fotos livres de BH, Minas e Brasil, escolhidas pelo título e pelo tema. Para acrescentar uma, ver `site/ferramentas/fotos.mjs`
- [ ] Mais fotos no banco: saúde, obras, segurança, mineração, Câmara dos Deputados; e as do dono
- [ ] Foto da própria notícia, quando a fonte permite: a Agência Minas aceita uso sem fins lucrativos com crédito; confirmar com a Agência Brasil e a Câmara de BH se a foto pode ser recolorida. Jornais ficam de fora, por direitos autorais e pelo princípio 3
- [ ] **Miniatura em cada notícia** (nova passada nas fotos): o estilo está aprovado, com o filtro na cor do eixo. Falta cada notícia ter uma foto pequena, vinda dela mesma e não ilustrativa: uma faixa vertical da foto, cortada até meio torta, só para dar cor e diferenciar. A foto grande atual (a do Mercado Central) agradou como foto de capa. A resolver antes: jornais (item acima)
- [x] **Capa: título, subtítulo e data.** "Radar Cívico" bem grande; embaixo, "Ocupar espaço na cidade e no mundo" e a data
- [ ] **Sol e lua atrás da serra**: animação na troca entre claro e escuro, com um sol ou uma lua no desenho do ícone do botão. Só anotado: não implementar agora
- [ ] **Montanhas com as cores dos eixos**: a serra da capa em rosa, azul e amarelo, uma cor por eixo. A explorar: mostrar 2 ou 3 versões antes de escolher
- [ ] **Previsão do tempo em BH**: ícone (sol, nuvem, chuva), máxima e mínima de hoje e, num quadrinho, os próximos dias. Fonte: INMET, que é oficial, permite a leitura e dá 5 dias, com hoje. O Open-Meteo fica de fora: o robots.txt não permite
- [x] **"Mostrar menos"** ao lado do "Mostrar mais", que hoje só cresce
- [ ] **Filtro de fontes em grupos**: páginas públicas primeiro, depois jornais. Vai crescer com as fontes
- [ ] Código de cores: hoje é um tom por eixo. Conversar sobre o que mais deve ter cor (tipo, relevância, novidade)
- [ ] Ideia: trazer o menu de instâncias para dentro da própria faixa
- [ ] Capa que muda com o eixo: Palácio das Artes (cultura), Praça Sete, Cidade Administrativa (política)
- [x] **Capa que muda com a instância**: BH, a serra do Curral; Minas, o Pico da Bandeira; Brasil, o Corcovado (por enquanto; o dono vai repensar); Mundo, as Américas de ponta a ponta. Para mudar um relevo, ver `site/ferramentas/relevo.py`

## 2. Cultura

- [x] Agenda com filtro de tipo, dia, lugar e grátis, mais os filmes em cartaz
- [x] Cinemas independentes (Belas Artes, Minas, Santa Tereza) e aviso de evento que sumiu da agenda
- [x] Casas que a agenda da Prefeitura não cobre: Clube de Jazz, Café com Letras, Teatro Feluma
- [x] Calendário clicável, com uma cor por tipo de programa
- [x] **Com dia marcado e Em cartaz com o mesmo peso**: duas colunas, como projetos e leis na política, cada uma com rolagem própria (no celular, uma embaixo da outra e sem rolagem dentro de rolagem). Em cartaz mostra a data limite em destaque ("até 20 dez") e começa pelo que acaba antes
- [x] **Ordem dos tipos**, para começar: oficinas e encontros, festas e feiras, teatro, shows, exposições, cinema. Vale dentro de cada dia: se valesse para a lista toda, os shows de hoje ficariam depois das oficinas de janeiro
- [x] **Cinema em duas colunas**, embaixo da agenda: independentes e outros cinemas
- [ ] **Calendário com setas** para os próximos meses. A coleta passa de 30 para 90 dias, o que custa uma página a mais de leitura. Para trás, só até hoje
- [ ] **Cores do calendário mais evidentes**: as bolinhas confundem. Testar ícone com bolinha; pede uma identidade visual, de preferência a mesma do mapa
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
- [ ] **Filtro "quem propõe"**: comissões e órgãos em cima; embaixo, deputados agrupados por partido. Partidos e deputados com mais textos vêm primeiro
- [ ] **Dois capítulos, Legislativo e Executivo**: primeiro as leis, como hoje; depois o que a Prefeitura e o governo de Minas estão fazendo. Fontes: Diário Oficial, notícias da Prefeitura, agenda do prefeito, Agência Minas
- Aprovado pelo dono, a repetir em BH e no Brasil: projetos e decretos lado a lado, com as notícias embaixo
- [ ] Projetos, leis e votações da Câmara de BH
- [ ] Projetos e leis do Brasil (Câmara e Senado, dados abertos; as duas fontes já foram testadas)
- [ ] **Ficha do político**, nesta ordem: o que propõe, como vota, o que dizem dele
- [ ] **Plenário ilustrado**: uma cabecinha por cadeira (ficha ao passar o mouse), que se reorganiza com animação por partido, por esquerda, centro e direita, ou por homens e mulheres. Começa pelas 41 cadeiras da Câmara de BH; a mesma peça serve à Assembleia, à Câmara, ao Senado e, na ONU, a países e continentes. A posição política de cada um é preenchida pelo dono. Ele vai mandar exemplos
- [ ] Apelido ou título mais claro para uma lei (seção 5)
- [ ] Mudanças de 2027: nova Mesa Diretora e suplentes que assumem

## 4. Economia, espaço e vida

O nome não é "Cidade" porque o eixo vale em todas as instâncias: é a vida no espaço, o que acontece. Não é feito só de notícias.

- [x] Temas dentro do eixo: economia, obras e moradia, transporte, saúde, educação, meio ambiente, segurança
- [x] Crimes, acidentes e tempo recolhidos num botão, sem destaque
- [ ] **Hierarquia de temas**: transporte, saúde e segurança são infraestrutura; definir os dois níveis. Em Minas, Brasil e Mundo, separar economia de vida sem gastar muito: as palavras-chave que já dão o tema servem de base, sem custo
- [ ] **Revisitar a classificação dos filtros iniciais**: faltam trabalho e classes sociais. Exemplo do dono: uma greve de ônibus não é só transporte, é também conflito de classes, operariado, CLT
- [ ] **Capítulo de mercado imobiliário**, com tema próprio (hoje está dentro de "Obras e moradia")
- [ ] **Brazil Journal e Metro Quadrado** (do mesmo grupo): o robots.txt permite a leitura, mas os termos de uso do Brazil Journal proíbem a coleta sem autorização por escrito. Pedir a autorização antes de ligar
- [ ] **Painel de números**, com fonte e data: dólar, Selic, inflação, mercado imobiliário de BH, minério, emprego (Novo Caged), população
- [ ] **Obras públicas**: o que está em obra, quanto custa, em que pé está; revitalizações
- [ ] **Bairros**: filtro por bairro, a começar por Santo Antônio; construção civil, lançamentos, fachadas ativas, associações de bairro
- [ ] Empresas e indústrias que abrem e fecham; inovação e tendências
- [ ] Mais adiante: Bolsa por setor, empresas brasileiras listadas fora, preço de carro (FIPE), prévias do PIB, indicadores da Prefeitura, endividamento das famílias
- [ ] Tudo resumido e ligado à vida de quem lê

## 5. Curadoria e relevância

- [ ] **Estrela**: segurar o dedo (ou o clique) em qualquer notícia, evento ou lei abre um menu para marcar como importante. Todos podem marcar, e a contagem dá relevância
- [ ] **Estrela vermelha**: a escolha do editor, que pode subir ao topo. O triângulo da bandeira de Minas foi cogitado, mas a estrela é mais clara
- [ ] **Link pessoal e link geral**: no pessoal, com login, o dono marca a estrela vermelha e corrige ou apelida títulos. Exige guardar dados de visitantes: rever a ADR 0004 antes
- [ ] Relevância das leis: em espera até a estrela existir

## 6. Entender melhor

- [ ] IA dá a cada item eixo, instância, tema e relevância, no lugar das regras de hoje. Estimativa: de 2 a 4 dólares por mês, com uma síntese semanal. Falta a chave da Anthropic
- [ ] A mesma notícia em vários veículos vira um assunto só
- [ ] Barra de equilíbrio: quantos veículos de cada lado cobriram (o dono preenche o `espectro`)
- [ ] Fontes: O Tempo, Itatiaia, Hoje em Dia, Metrópoles MG

## 7. Depois

- [ ] Página e link próprios para cada assunto; notas, seguir assuntos, avisos no Telegram
- [ ] Quem mexe ponteiro; oferta × demanda; gasto fora do padrão; comparação com outras cidades
- [ ] Eleições (TSE), Instagram, Radar Imobiliário, Estilo de vida
- [ ] Mundo: leis da União Europeia, dos Estados Unidos e da ONU; inovação; Nobel, livros e tendências
- [ ] Edição semanal
