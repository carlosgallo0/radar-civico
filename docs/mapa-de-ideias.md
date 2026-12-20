# Mapa de ideias

Resumo das ideias do dono nas conversas de 10 a 12/12/2026 (83 pedidos em 15 sessões), para priorizar e reorganizar o [backlog](backlog.md). O backlog continua sendo a lista de trabalho: este arquivo mostra o desenho geral e os padrões.

> Retrato de 12/12/2026, com poucos ajustes depois. As marcas ✅ 🟡 ⬜ podem estar velhas: o estado atual está no [backlog](backlog.md) e no [que já foi feito](backlog-feito.md).

## 1. Os padrões

O que se repete nos pedidos, mesmo quando o assunto muda.

1. **A matriz.** Tudo se organiza em eixo × instância (Política; Economia, espaço e vida; Cultura × BH+, Minas, Brasil, Mundo). A proposta nova é uma terceira dimensão, os **épicos**: temas que atravessam os três eixos e as quatro instâncias.
2. **Os três primeiros, o resto recolhido.** Agenda do prefeito, obras, Executivo, fontes, créditos das fotos, crimes e acidentes: o importante aparece e a cauda longa fica num bloco que abre. É o mesmo pedido de "capítulos que se colapsam".
3. **Duas colunas com o mesmo peso.** Projetos e leis; dia marcado e em cartaz; cinemas independentes e outros. Quando duas listas são do mesmo nível, ficam lado a lado, cada uma com a sua rolagem.
4. **A cor ainda não basta.** Apareceu ao menos cinco vezes: bolinhas do calendário que confundem, tipos de evento misturados, cores dos eixos nas montanhas, cor nos gráficos de contas. A direção é cor com ícone ou com forma de pílula, nunca cor sozinha.
5. **Um menu em cada item.** Clicar e segurar, ou o botão direito, aparece em cinco pedidos diferentes: estrela, estrela vermelha do editor, apelido para a lei, reclassificar, ligar um item a outro. É uma peça só, o "menu do átomo".
6. **Tudo filtra tudo, como num BI.** Calendário, mapa e lista se filtram entre si; gráficos abrem gráficos com um clique; a cabecinha do vereador abre a ficha dele.
7. **Pessoas e lugares com rosto.** Cabecinhas no plenário, ícone para cada casa de cultura, relevos da capa, fotos com a cor do eixo. A identidade visual é parte do produto, não acabamento.
8. **Custo perto de zero.** Palavras-chave antes de IA, Mundo sem gastar tokens, coleta que pode ser mais espaçada. A classificação de hoje (`pipeline/classificar.py`) já é toda por palavras-chave, sem custo.
9. **O dono ensina o sistema.** Reclassificar, estrela vermelha, voto dos usuários com o voto do dono acima de todos. A curadoria humana é o caminho para melhorar sem IA.
10. **Perguntas, não pilhas de dados.** O pedido mais recente: o painel de contas deve responder "a cidade está saudável?", não mostrar dívida e orçamento soltos.
11. **Excesso à vista.** Eventos repetidos na cultura, a mesma notícia em vários jornais, conexões que se repetem. Agrupar virou necessidade, não detalhe.

## 2. O que já foi pedido, por tópico

✅ feito · 🟡 em parte · ⬜ falta. O detalhe de cada item está no backlog.

### Estrutura e navegação

- ✅ Três faixas verticais, uma por eixo, que se abrem e recolhem; menu de instâncias; BH+ no lugar de "BH e entorno"
- ✅ Período até 1 ano; fonte como filtro secundário
- ✅ Capa: título, subtítulo, data, tempo em BH, relevo que muda com a instância e relevos escondidos
- ✅ Modo claro e escuro
- 🟡 Fotos: feito o piloto da faixa diagonal com 100 px e a cor do eixo; cartazes de filmes pelo TMDB
- ⬜ **Épicos** como terceira dimensão da matriz (novo, 12/12)
- ⬜ **Átomos e moléculas**: cada notícia, lei, evento ou dado é uma célula; capítulos que se colapsam (novo, 12/12)
- ⬜ **Trilho de navegação**: pontinhos na lateral, um por capítulo, como nas conversas do Claude (novo, 12/12)
- ✅ Sol e lua sobre a serra, com balão · ⬜ montanhas nas cores dos eixos; capa que muda com o eixo
- ⬜ Botão de sugestões (aviãozinho de papel), assinatura e endereço com mais credibilidade
- ✅ **Citação a cada 12 horas** sob o subtítulo, de um banco feito à mão: [banco de citações](banco-de-citacoes.md) (novo, 12/12). Kingdon (janela de oportunidade) e Downs (ciclo de atenção) também servem de base para o **Em alta**

### Política

- ✅ Projetos e leis lado a lado, por natureza (muda regra, homenagem, rotina) e tema; filtro "quem propõe"
- ✅ Câmara de BH (leis), Assembleia, Câmara e Senado
- 🟡 Executivo: primeira versão em BH; faltam grandes obras, Diário Oficial e Governo de Minas
- ✅ Contas públicas: termômetro, de onde vem e para onde vai o dinheiro, emendas Pix, gasto diário de BH
- ⬜ **Contas que respondem perguntas**: saúde financeira com semáforo; podar o que não conta história (novo, 12/12)
- ⬜ Plenário de cabecinhas e ficha do político; agora também **quanto cada um gasta** (novo, 12/12)
- ⬜ **Seguir o dinheiro até a empresa**: pagamentos da Prefeitura por CNPJ, quem é cada empresa, gráficos que abrem gráficos (novo, 12/12)

### Economia, espaço e vida

- ✅ Temas (economia, obras e moradia, transporte…); ocorrências recolhidas; painel com Selic, dólar, inflação e desemprego
- ⬜ Hierarquia de temas; trabalho e classes sociais (o exemplo da greve de ônibus)
- ⬜ Mercado imobiliário (Brazil Journal e Metro Quadrado já ligados), obras públicas, bairros (Santo Antônio), empresas que abrem e fecham
- ✅ **Em alta**: o que está quente nas últimas 24 horas, 7 e 60 dias, numa linha ordenada em vez da nuvem de palavras (12/12)

### Cultura

- ✅ Agenda em dois feeds, calendário com setas, só grátis em destaque, lugares em grupos, cinema em bloco próprio, aviso de evento que sumiu
- 🟡 Cinema: separado e com rolagem própria nas colunas, mas ainda misturado
- ✅ **Hora do evento**: manhã, tarde e noite; "já começou" discreto; "em 2 h"
- ✅ **Tipos em pílulas** com cor forte e ícone
- ⬜ Um feed por tipo grande, a testar
- ⬜ Mapa estilizado de BH com ícone por casa; resumo animado; "imperdível da semana"
- ⬜ Gênero e país dos filmes (o dado já chega)

### Instâncias

- **BH+**: a mais completa. Falta o filtro por bairro e por regional.
- **Minas**: Assembleia e notícias; falta o Executivo e separar economia de vida.
- **Brasil**: Câmara, Senado e notícias; faltam a situação dos projetos e a dívida em % do PIB.
- **Mundo**: ONU, UE, EUA, China, Mercosul, cultura com Nobel e Cannes. Falta IA e tecnologia, economia global e painéis.

### Curadoria e classificação

- ⬜ Estrela para todos; estrela vermelha do dono
- ⬜ **Reclassificar** pelo menu, com marca para o sistema aprender (11/12)
- ⬜ **Ligar itens**: a lei com a notícia sobre ela; favoritar (novo, 12/12)
- ⬜ **Voto dos usuários** na classificação, com o voto do dono acima de todos (novo, 12/12)
- ✅ A mesma notícia em vários veículos vira um cartão só, com "também em" (14/12, sem IA)

### Automação e bastidores

- ✅ Um conector que quebra não derruba os outros; aviso de fonte que falhou
- ✅ Disparo da coleta: um Worker do Cloudflare chama a coleta 4 vezes por dia desde 11/12; o cron do GitHub fica de reserva ([ADR 0014](decisoes/0014-disparo-pelo-cloudflare.md))
- ⬜ Newsletters por e-mail (Vem Curtir, Culturadoria)
- ✅ **Em alta sem IA**: contar palavras do título e da linha fina na exportação e comparar com a janela anterior
- ⬜ **Regras aprendidas**: cada reclassificação do dono vira uma palavra-chave ou exceção, revista por ele antes de valer

## 3. As ideias novas, com uma proposta de desenho

### Épicos

> **Fechado em 12/12/2026:** os épicos são os cinco do [briefing dos épicos](EPICOS_E_REFERENCIAS.md) ([ADR 0010](decisoes/0010-cinco-epicos.md)). O texto abaixo fica como registro da proposta.

Rascunho do dono: **moradia; orçamento e finanças pessoais; IA e disrupção tecnológica, com trabalho; saneamento e meio ambiente; comunidade e cultura**. Ficaram de fora, por enquanto, segurança, o uso do Centro e a mudança de atenção e cognição, que precisam caber em algum deles.

Proposta:

- O épico é uma **etiqueta**, não uma gaveta (como os pilares no princípio 4). Uma notícia sobre aluguel em BH continua no eixo de Economia e na instância BH+, e ganha o épico "moradia".
- Começa por **palavras-chave**, como os temas de hoje: custo zero. Dá para medir, com o banco atual, quantos itens caem em cada épico antes de fechar a lista. Se um épico pega 2% e outro 40%, a lista está desequilibrada.
- Na tela, o épico entra primeiro como **filtro** (pílulas no cabeçalho, como as instâncias) e só depois como navegação própria. A matriz 3D pode ser só isso: eixo é a faixa, instância é o menu, épico é a lente.
- Sugestão para os temas soltos: segurança e uso do Centro cabem em "Vida na cidade" ou num épico de espaço público; atenção e cognição, em "IA e disrupção".

### Átomos, moléculas e trilho

Como quebrar o site de hoje nessa linguagem:

| Nível | O que é | Exemplos de hoje |
| --- | --- | --- |
| Átomo | Uma célula com um item | uma notícia, uma lei, um evento, um filme, um número do painel |
| Molécula | Uma lista ou um gráfico de átomos do mesmo tipo | "Projetos", "Com dia marcado", "Cinemas independentes", o termômetro do orçamento |
| Capítulo | Um conjunto de moléculas que se recolhe | Legislativo, Executivo, Contas públicas, Agenda, Cinema, Painel de números |
| Faixa | Um eixo | Política; Economia, espaço e vida; Cultura |

- **Todo átomo tem o mesmo esqueleto** (tipo, título, data, fonte, foto, eixo, instância, tema, épico) e um tipo que diz como desenhar. Isso permite um único menu de ações para todos.
- **Todo capítulo se recolhe**, mostra quantos itens tem e lembra se estava aberto.
- **Trilho de navegação**: uma coluna de pontinhos na lateral, um por capítulo da faixa aberta, com o nome ao passar o mouse e o ponto atual destacado. Clicar leva ao capítulo. A onda que o dono viu no Claude é o efeito de os pontos vizinhos crescerem.
- **Menu do átomo** (botão direito no computador, toque longo no celular): estrela, reclassificar, ligar a outro item, apelidar. Primeiro só para o dono; depois para todos.

Tudo que é do dono (reclassificar, apelido, estrela vermelha) precisa de login e de uma tabela nova. Hoje o site é estático: rever antes a [ADR 0004](decisoes/0004-site-em-astro.md). Com voto de visitantes, vale a LGPD.

### Em alta, em vez da nuvem de palavras

A nuvem clássica fica feia e difícil de ler. Proposta:

- Uma **lista ordenada de assuntos**, com barra do tamanho da contagem e uma seta de quanto cresceu em relação à semana anterior. Exemplo: "ônibus · 14 notícias · ↑ 5×", por causa da greve.
- Duas janelas, 24 horas e 7 dias, e um filtro por instância.
- Clicar num assunto filtra as notícias dele.
- **Sem IA**: contar palavras e pares de palavras dos títulos na exportação, tirar as palavras comuns e comparar com a semana anterior. A IA pode entrar depois só para dar nome ao assunto, uma vez por dia.
- O mesmo mecanismo serve para agrupar a mesma notícia de vários jornais num só assunto (as "caixas" ou feeds paralelos que o dono imaginou).

### Classificação que aprende sem IA

1. O dono reclassifica pelo menu; o sistema grava antes e depois.
2. Uma vez por semana, um relatório mostra os erros mais comuns ("6 notícias de Nova Lima foram para Minas").
3. O dono aprova a correção, que vira palavra-chave ou exceção em `pipeline/classificar.py`.
4. Mais tarde, visitantes votam; o voto do dono vale sobre todos.

### Hora dos eventos

- **Manhã** das 5h às 11h59, **tarde** das 12h às 17h59, **noite** das 18h às 4h59. A noite da madrugada conta para o dia em que começou.
- Evento de hoje que já começou: texto em cinza e um selo discreto "começou".
- Evento de hoje que começa em até 5 horas: "em 2 h".
- Filtro e agrupamento por manhã, tarde e noite. Mais adiante, a visão em quadro (como o Planner), com colunas que o usuário escolhe: período, tipo ou lugar.
- A conta é feita no navegador, com a hora de quem lê; não depende da coleta.

### Tipos de evento

- **Pílulas** no lugar das bolinhas, cada uma com cor forte e ícone; o número do calendário ganha a pílula do tipo dominante ou várias marquinhas.
- Testar um feed por tipo grande (música, teatro e dança, exposições, cinema), como molécula própria.
- Cinema já tem bloco; falta rolagem própria nas colunas, que hoje crescem demais.

### Contas públicas por perguntas

Podar e reorganizar em torno de três perguntas:

1. **A cidade está saudável?** Arrecadação contra dívida e folha, com semáforo verde, amarelo e vermelho pelos limites da Lei de Responsabilidade Fiscal.
2. **De onde vem e para onde vai?** Os gráficos que já existem, juntos.
3. **Quem recebe?** O gasto diário por empresa, que abre a ficha da empresa (CNPJ, atividade, desde quando existe, quanto recebeu no ano).

O radar nunca chama nada de "suspeito": mostra os fatos e deixa a leitura com quem lê. Empresas, sim; MEI pode expor uma pessoa (princípio 7), então fica de fora ou aparece sem o nome.

## 4. Uma ordem possível

Para o dono decidir; cada linha é um ou mais PRs.

1. **Rápido, sem decisão**: rolagem própria no cinema; manhã, tarde e noite com "começou" e "em 2 h"; pílulas de tipo na agenda.
2. **Fundação do átomo**: um esqueleto comum para todos os itens, capítulos que se recolhem e o trilho de navegação. Não muda o que aparece; muda como é montado e prepara o resto.
3. **Em alta**, sem IA, na faixa de Economia.
4. **Épicos**: fechar a lista com as contagens reais e entrar como filtro.
5. **Menu do átomo para o dono**: reclassificar, estrela vermelha e ligar itens; login e tabela nova.
6. **Contas por perguntas** e o semáforo de saúde financeira.
7. **Plenário de BH** com gastos por vereador, e depois seguir o dinheiro até a empresa.
8. **Voto dos visitantes**, quando houver gente usando.
