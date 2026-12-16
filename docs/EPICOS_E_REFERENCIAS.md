# Radar Cívico — Épicos, filosofia de produto e capítulo de Referências

Briefing para o Claude Code · dezembro de 2026

> **Atualizado em 12/12/2026.** O dono decidiu as pontas da seção 8 e mudou alguns subtemas: Saúde foi para Vida longa, "Aprendizado e attensity" virou "Aprendizado e atenção" e Orçamento e gestão ganhou Conjuntura. Vale o que está na [ADR 0013](decisoes/0013-pontas-dos-epicos.md) e em [`taxonomia.yaml`](taxonomia.yaml).
>
> **Atualizado em 15/12/2026.** "Ocupar a cidade" e "Convivência" viraram **Conviver na cidade**, e Conjuntura passou a se chamar **Macroeconomia** ([ADR 0016](decisoes/0016-conviver-na-cidade-e-macroeconomia.md)).

---

## 0. Como usar este arquivo

Este arquivo continua o trabalho que já fizemos juntos no Radar Cívico. Ele traz três coisas:

1. A **definição final dos épicos**: 5 faróis temáticos com seus subtemas.
2. A **filosofia de produto**, que deve guiar as decisões de desenvolvimento.
3. Um **capítulo novo de Referências**, que monitora estudos, relatórios e casos de sucesso publicados por fóruns de cidades.

**Primeira tarefa (já está mapeada no backlog): desenvolver e mapear os épicos.** Use este arquivo como fonte de verdade para nomes, subtemas e definições.

Já discutimos épicos e funcionalidades antes. Se algo daqui conflitar com o que já existe no repositório, siga este arquivo para nomes e conceitos. Para funcionalidades já desenhadas, preserve o que existe e faça a ponte. Registre cada conflito em `docs/decisoes/`.

Nas próximas semanas, vou muitas vezes só dizer **"siga desenvolvendo o backlog"**. A seção 9 explica como trabalhar com pouca participação minha.

Salve este arquivo em `docs/EPICOS_E_REFERENCIAS.md` e faça o `CLAUDE.md` apontar para ele.

---

## 1. Contexto em uma página

O Radar Cívico é um portal pessoal, que depois poderei compartilhar com amigos, para ler com calma e formar opinião sobre Belo Horizonte e a região metropolitana. Depois ele se expande para Minas Gerais, o Brasil e o mundo.

O objetivo é entender quem faz o quê, quem paga a conta e o que funciona. O app já tem eixos de navegação (Política, Economia, Espaço, Cultura e afins) e filtros (economia, obras e moradia, transporte, saúde, meio ambiente, segurança).

O Radar mostra três tipos de conteúdo:

- **Notícias:** o que aconteceu.
- **Dados:** indicadores com fonte e data.
- **Referências (novo):** estudos, relatórios e casos de outras cidades.

Ele também tem uma postura editorial:

- **Equilíbrio:** fontes de diferentes espectros lado a lado; boas notícias e avanços também entram.
- **Quem paga a conta:** toda política social tem um custo e uma estrutura econômica por trás. O Radar deve deixar isso visível, sem tomar partido. Estou aberto a me convencer de que responsabilidade fiscal e política social são compatíveis, ou de que não são, e quero ler os dois lados.

---

## 2. Conceitos: eixos, épicos e lentes

- **Eixos** são a navegação estrutural do app: Política, Economia, Espaço, Cultura etc.
- **Épicos são faróis transversais.** Atravessam todos os eixos, não são mutuamente exclusivos e não precisam cobrir tudo.
  - Uma notícia, dado ou referência pode pertencer a vários épicos.
  - Cada vínculo tem um peso de 0 a 1 (tabela `item_epico`), como já fazemos com os pilares.
  - **Não amarre um épico a um eixo principal.**
- **Subtemas** detalham cada épico, de 2 a 4 por épico.
- **Lentes** valem para todos os épicos:
  - **Desigualdade territorial:** quem é afetado, em qual regional, bairro ou município da RMBH.
  - **Evidência:** o que funcionou em outros lugares (Brasil e exterior) e o que diz a pesquisa.
- A taxonomia fica versionada em `docs/taxonomia.yaml`: eixos, épicos, subtemas, lentes, palavras-chave e exemplos.

---

## 3. Os 5 épicos

Ordem de exibição: 1 a 5. A iconografia deve seguir os nomes (no épico 2, Saneamento vem antes de Clima, e o ícone puxa para água e esgoto).

### Épico 1 — Direito à cidade

**Pergunta-guia:** todo mundo consegue viver com dignidade em BH, com casa, transporte, segurança, saúde e acesso aos recursos da cidade?

**Subtemas:**

1. **Moradia:** déficit, aluguel, favelas e comunidades urbanas, Centro e reocupação, regularização.
2. **Mobilidade:** transporte coletivo e quem paga por ele, tempo de deslocamento, segurança viária, mobilidade ativa.
3. **Segurança:** violência letal, mortes por causa indeterminada, sensação de segurança, prevenção.
4. **Saúde:** fica aqui provisoriamente; atenção primária, filas, saúde ligada ao território.

**Por que importa:**

- O Brasil tinha déficit de 5,77 milhões de moradias em 2024 (7,4% dos domicílios). Desse total, 62% são famílias de até 3 salários mínimos que gastam mais de 30% da renda com aluguel (FJP).
- Minas Gerais tem o 3º maior déficit do país.
- 16,4 milhões de pessoas (8,1%) vivem em 12.348 favelas e comunidades urbanas (Censo 2022).
- Homicídios caíram para 20,1 por 100 mil em 2024, a menor taxa da série, mas os homicídios "ocultos" cresceram 88,6% (Atlas da Violência 2026).
- Ônibus custam R$ 75,7 bilhões por ano, com cerca de 20% de subsídio. A tarifa zero está em 146 cidades, e 8 já voltaram atrás (NTU 2026). O Marco Legal do Transporte Público Coletivo (Lei 15.432/2026) saiu em junho de 2026.
- A ONU-Habitat (World Cities Report 2026) diz que a crise de acessibilidade da moradia está em nível recorde. O relatório usou a Izidora, em BH, como caso de campo.

**Casos de referência:**
- Viena: cerca de 50% da população em moradia subsidiada.
- Medellín: urbanismo social, Metrocable, parques-biblioteca.
- Fortaleza: mortes no trânsito caíram 50,3% entre 2010 e 2019, com o trânsito tratado como saúde pública.

**Dados:** FJP (déficit habitacional), IBGE (Censo 2022: favelas e deslocamentos), Atlas da Violência (Ipea/FBSP), Sejusp-MG, DataSUS, NTU, dados de mobilidade e saúde da PBH.

### Épico 2 — Saneamento e clima

**Pergunta-guia:** a cidade tem água, esgoto e lixo resolvidos, e aguenta o calor e a chuva que vêm aí?

**Subtemas:**

1. **Saneamento:** água, coleta e tratamento de esgoto, perdas de água, resíduos.
2. **Clima:** chuva, enchente, calor extremo, áreas de risco, alertas, verde e rios urbanos.

**Por que importa:**

- Mais de 30 milhões de brasileiros não têm água potável e cerca de 90 milhões não têm coleta de esgoto (Trata Brasil 2026).
- O país investe R$ 137 por habitante ao ano em saneamento, contra R$ 225 necessários.
- As perdas de água são de 39,5%, contra uma meta de 25%.
- A meta do Marco Legal é 99% de água e 90% de esgoto até 2033.
- Enchentes de 2024 no RS: 478 municípios, cerca de 2,4 milhões de pessoas atingidas, 183 mortes. Os alertas chegaram a toda a população em só 42,9% das cidades atingidas.
- Calor extremo é o desastre climático mais letal do mundo (C40).

**Casos de referência:**
- Estado de São Paulo antecipou a universalização do saneamento para 2029.
- Cidades do programa C40 Cool Cities (inclui Fortaleza, Rio e Salvador): árvores, sombra, despavimentação, alertas.
- Barcelona (superquadras): menos ruído e poluição, mais bem-estar.

**Dados:** Sinisa, rankings Trata Brasil e ABES, INMET, Cemaden, Defesa Civil de BH, Copasa.

### Épico 3 — IA e trabalho

**Pergunta-guia:** quem está crescendo, quem está perdendo e o que a IA muda no trabalho e na vida econômica de BH?

**Subtemas:**

1. **IA e disrupções do trabalho:** automação, novos modelos de trabalho, plataformas, requalificação, IA no setor público.
2. **Emprego e renda:** saldo de vagas por setor, salários, informalidade.
3. **Empresas e investimentos:** aberturas e fechamentos, grandes investimentos, setores em alta e em queda.

**Por que importa:** nas regiões metropolitanas da OCDE, 52% do emprego é muito exposto à IA generativa, contra 42% no resto (OCDE 2026). Entre líderes de cidades, 69% citam a confiança do público como barreira para adotar IA.

**Dados:** Novo Caged, RAIS, CNPJ (Receita Federal), Base dos Dados, OCDE (Regions and Cities at a Glance).

### Épico 4 — Orçamento e gestão

**Pergunta-guia:** quem paga a conta, quanto devemos e o dinheiro público vira resultado?

**Subtemas:**

1. **Finanças públicas:** orçamento, dívida, receita, gastos obrigatórios, quanto custa cada política.
2. **Finanças privadas:** endividamento das famílias, custo de vida, renda disponível. É "o bolso e o cofre".
3. **Máquina pública:** quem faz o quê entre União, estado e município; quanto custa a estrutura (municípios pequenos com Câmara e prefeitura próprias); metrópole e consórcios; dados e IA no governo. Nome provisório, ver pontas em aberto.

**Funcionalidade-âncora: "Sua parte da dívida".** Mostrar a dívida pública por habitante de BH. Minha conta de padaria dá cerca de R$ 57 mil (União) + R$ 9 mil (estado) + R$ 1 mil (município), ou uns R$ 70 mil por pessoa. A ideia é sensibilizar: vale igual para criança, idoso, morador de rua e milionário. Regras:

- Calcule cada esfera com fonte oficial e data (Banco Central, Tesouro Nacional/STN, Siconfi, Tesouro de MG, PBH). Deixe claro se é dívida bruta ou líquida.
- **Evite dupla contagem.** Parte relevante da dívida de MG é devida à própria União. Mostre as três esferas separadas e também um número consolidado, explicando o método numa nota curta.
- Mostre a evolução no tempo e o custo de juros por habitante.
- Sempre ao lado: o que esse dinheiro financiou e o que a literatura diz sobre dívida, crescimento e gasto social, com os dois lados.

**Dados:** Banco Central (SGS e estatísticas fiscais), Tesouro Nacional (Siconfi), IFI do Senado, Tesouro de MG, portal da transparência da PBH, Banco Central (endividamento das famílias), Ranking de Competitividade CLP.

### Épico 5 — Redes humanas

**Pergunta-guia:** onde e como as pessoas se encontram, aprendem e envelhecem, e como proteger a atenção humana na era da IA?

**Subtemas:**

1. **Ocupar a cidade:** cultura, rua, praça, fachadas ativas, eventos gratuitos, forró e dança. Ponta em aberto: pode migrar para Direito à cidade.
2. **Aprendizado e attensity:** educação, alfabetização, aprender ao longo da vida, e proteger a atenção num mundo de telas e IA (empobrecimento cognitivo, desconexão). "Attensity" vem do livro *Attensity!*, do coletivo Friends of Attention (Penguin). Confirmar o termo comigo.
3. **Vida longa:** envelhecimento, cuidado, cidade amiga da pessoa idosa.
4. **Convivência:** redes de vizinhança, associações de bairro, solidão, confiança.

Este épico é prioridade para mim.

**Por que importa:** 15,6% da população tem 60 anos ou mais, alta de 56% desde 2010 (Censo 2022), e a maioria das cidades não se preparou.

**Casos de referência:**
- Sobral (CE): saiu da 1.366ª posição no Ideb (2005) para a 1ª (2017), com alfabetização na idade certa e continuidade entre gestões.
- Bogotá: Sistema Distrital de Cuidado e "Manzanas del Cuidado".

**Dados:** Inep (Ideb, alfabetização), Censo 2022, agenda cultural coletada pelo próprio Radar.

---

## 4. Filosofia de produto: os três fluxos

Esta seção deve guiar as decisões de desenvolvimento. Também quero entender melhor o tema, então crie no app uma página curta, "Como o Radar pensa", explicando isso em linguagem simples.

**A ideia (John Kingdon, 1984).** Políticas públicas mudam quando três fluxos independentes se encontram:

- **Problemas:** o que a sociedade reconhece como problema, puxado por dados, crises e tragédias.
- **Soluções:** propostas que técnicos e acadêmicos guardam, às vezes por anos, esperando a vez.
- **Política:** o humor do momento, eleições, quem governa, orçamento.

Quando os três se alinham, abre-se uma **janela**. Exemplo hipotético: uma enchente grande (problema), um projeto de contenção já pronto (solução) e um ano eleitoral (política). A obra sai. Muitas vezes a solução existe antes do problema e espera uma oportunidade.

**Princípios derivados:**

1. **Separe os três fluxos nos dados.** Todo item pode ser marcado como `problema`, `solucao` ou `politica` (além de épico e subtema). Demandas, propostas e casos de sucesso, votações e orçamento são tipos diferentes.
2. **Detecte janelas.** Quando um subtema tem os três fluxos subindo ao mesmo tempo (mais notícias de problema, solução disponível na biblioteca, movimento político na Câmara, na prefeitura ou no orçamento), o Radar mostra o selo "janela aberta".
3. **O capítulo de Referências é o estoque de soluções.** Ele existe para que, quando a janela abrir em BH, a gente saiba o que funcionou em outros lugares.
4. **Pergunte quem pede cada lei** (George Stigler, 1971). Regulação tem demanda de grupos interessados. Cada lei ou projeto deve mostrar quem defende, quem se opõe e quem ganha.
5. **Problema antes de solução** (PDIA, Harvard). Toda demanda vira uma ficha de problema local, com evidência, antes de se ligar a uma solução importada.
6. **Compare com cidades parecidas** (Tiebout, 1956: as pessoas "votam com os pés" entre cidades). Benchmarks com cidades de porte e contexto semelhantes valem mais que com Viena ou Copenhague.

**Checklist para qualquer funcionalidade nova:** qual fluxo ela ajuda a enxergar? Ela mostra quem paga e quem ganha? Ela compara com evidência? Se não fizer nenhuma das três coisas, questione a prioridade.

---

## 5. Novo capítulo: Referências

**O quê:** um capítulo dentro de cada aba temática (começando pela aba Economia). Ele traz estudos, relatórios (inclusive PDFs), casos de sucesso e dilemas publicados por fóruns e instituições de cidades, compactados e organizados pelos épicos. Não são notícias: é conhecimento de fundo.

**Idiomas:** português primeiro. Se não houver versão em português, inglês ou espanhol são bem-vindos. **O resumo sai sempre em português**, com o idioma original indicado.

**Fontes a monitorar (descubra a página de publicações, o RSS ou o sitemap de cada uma):**

- **Globais:**
  - ONU-Habitat (World Cities Report, relatórios do Fórum Urbano Mundial, dados do ODS 11)
  - OCDE (Regions and Cities at a Glance, trabalhos sobre cidades)
  - C40, ICLEI e Cities Alliance
  - Banco Mundial (Open Knowledge Repository)
  - Bloomberg Cities (Johns Hopkins), Bloomberg Philanthropies, Brookings (metrópoles)
  - Smart City Expo World Congress (Barcelona) e WRI (Ross Prize for Cities)
- **América Latina, em espanhol e português:** BID (publicações, muitas em português), CAF, Cepal.
- **Brasil:**
  - Ipea (inclui Atlas da Violência), FBSP, Fundação João Pinheiro, IBGE
  - Instituto Trata Brasil, ABES, NTU
  - CLP (Ranking de Competitividade), Instituto Cidades Sustentáveis (IDSC-BR)
  - WRI Brasil, ITDP Brasil, Observatório das Metrópoles
  - IFI do Senado e Tesouro Nacional (fiscal), FGV IBRE
- **BH:** Observatório do Milênio e painel ODS da PBH, Movimento Nossa BH (Mapa das Desigualdades), UFMG.

**Pipeline:**

1. Coletar títulos, datas, links e PDFs. Respeitar robots.txt e termos de uso; nada de contornar paywall. Órgãos públicos seguem a Lei de Acesso à Informação ([ADR 0015](decisoes/0015-fontes-publicas-seguem-a-lai.md)).
2. Classificar com Haiku: épico(s) com peso, subtema, fluxo (problema/solução/política), tipo (estudo, caso de sucesso, dado, debate), idioma, abrangência (global, América Latina, Brasil, BH).
3. Resumir em ficha curta: o que é, 3 achados, "o que BH pode aprender" e link para o original.
4. Deduplicar, por exemplo o mesmo relatório divulgado por várias fontes.
5. Exibir no capítulo como cartões, com filtros por épico, tipo e idioma.
6. Fazer um destaque semanal com as 3 leituras da semana por épico.

**Biblioteca inicial de casos (seed):**
- Sobral: educação.
- Fortaleza: segurança viária.
- Bogotá: sistema de cuidado.
- Viena: moradia.
- Medellín: urbanismo social, com o debate sobre causas.
- Barcelona: superquadras.
- Estado de SP: saneamento.
- C40 Cool Cities: calor.

**Dilemas da nossa era (seed para estudos):**
- Moradia inacessível
- Cidade informal
- Calor e eventos extremos
- Morar perto do emprego
- Envelhecimento
- IA e trabalho
- IA no governo e confiança
- Desigualdade e autonomia fiscal das cidades

**Regra de equilíbrio:** em temas contestados, como responsabilidade fiscal e gasto social, tarifa zero ou privatização do saneamento, traga referências dos dois lados e marque isso no cartão.

---

## 6. Benchmarks de produto: o que copiar

| Referência | O que é | O que vira no Radar |
| --- | --- | --- |
| Councilmatic (Chicago, NY) | Leis, comissões e vereadores, atualizados toda noite | Página por vereador e por lei |
| Querido Diário (OKBR) | Raspagem e busca de diários oficiais de 350 cidades | Fonte para a RMBH; modelo de busca no DOM |
| Ground News | Mostra quem cobriu cada notícia e o "ponto cego" de cada lado | Barra de equilíbrio por pauta |
| TheyWorkForYou (Reino Unido) | Votos e discursos de parlamentares em linguagem simples | Linguagem simples nas páginas de vereador |
| Observatório do Milênio (PBH) | Cerca de 170 indicadores ODS de BH | Indicadores-âncora dos épicos |
| Nossa BH | Mapa das desigualdades por bairro | Lente de desigualdade territorial |
| IDSC-BR e Ranking CLP | Rankings comparando cidades brasileiras | "BH comparada com cidades parecidas" |
| Base dos Dados | Dados públicos tratados (Caged, RAIS, TSE, CNPJ) | Atalho de dados |
| Decidim (Barcelona) | Plataforma de participação cidadã | Futuro: leitores comentam demandas |

---

## 7. Mapa de funcionalidades (vira backlog)

Transforme em issues pequenas. A ordem sugerida está abaixo, mas ajuste com o que já existe no repositório.

**A. Taxonomia e dados**
1. `docs/taxonomia.yaml` com os 5 épicos, subtemas, lentes, fluxos, palavras-chave e exemplos.
2. Tabelas `epico`, `subtema`, `item_epico` (peso 0–1), `item_fluxo`.
3. Reclassificar com Haiku o acervo existente nos épicos; criar um relatório de cobertura (itens sem épico, épicos sem dados).

**B. Navegação por épicos**
4. Mapa do todo: os 5 épicos como cartões, com volume e "temperatura" da semana.
5. Ficha de épico: pergunta-guia, subtemas, indicadores-âncora, notícias, referências, casos.
6. Trilho lateral com dots: um por capítulo, hover com prévia, clique leva ao capítulo, o dot ativo acompanha a rolagem.
7. Maximizar e minimizar capítulos: recolhe para uma linha ou abre em tela cheia; o estado fica salvo no navegador.
8. Menus dos eixos mostram os épicos relacionados; chips de subtema; "ver também" entre épico, eixo e bairro.
9. Iconografia dos 5 épicos.

**C. Referências**
10. Conectores das fontes da seção 5 (começar por ONU-Habitat, OCDE, BID, Ipea, FJP e Trata Brasil).
11. Pipeline de classificação e resumo em português.
12. Capítulo Referências na aba Economia, depois nas outras abas.
13. Biblioteca de casos com o seed da seção 5.
14. Destaque semanal de leituras por épico.

**D. Filosofia aplicada**
15. Campo `fluxo` (problema, solução, política) em todos os itens.
16. Selo "janela aberta" por subtema.
17. Campo "quem defende, quem se opõe" em leis e projetos.
18. Página "Como o Radar pensa".

**E. Orçamento e gestão**
19. "Sua parte da dívida": por esfera e consolidado, com método, série histórica e juros por habitante.
20. Painel de finanças das famílias: endividamento e custo de vida.

**F. Indicadores e benchmarks**
21. Indicadores-âncora por épico, com fonte e data.
22. "BH comparada com cidades parecidas" (IDSC-BR e CLP).

---

## 8. Pontas em aberto (não decida sozinho; registre e me pergunte)

1. "Ocupar a cidade" fica em Redes humanas ou migra para Direito à cidade?
2. Saúde fica provisoriamente em Direito à cidade; pode virar subtema próprio em outro épico.
3. Nome do 3º subtema de Orçamento e gestão ("Máquina pública" é provisório).
4. Confirmar o termo "attensity" e a referência do livro.
5. Método final da dívida por habitante: bruta ou líquida, e regra de consolidação.

---

## 9. Modo autônomo: "siga desenvolvendo o backlog"

Quando eu disser só isso:

1. Leia `CLAUDE.md`, este arquivo, `docs/taxonomia.yaml`, o backlog (issues abertas) e `docs/ideias-em-aberto.md`.
2. Escolha a próxima issue pela ordem do mapa de funcionalidades, priorizando o que destrava outras e o que tem fonte de dados gratuita.
3. Trabalhe em PRs pequenos, com testes, e atualize o backlog ao terminar: feche a issue e crie as que surgirem.
4. Registre decisões de produto em `docs/decisoes/` (ADR curta) e ideias novas em `docs/ideias-em-aberto.md`.
5. **Pare e me pergunte** quando:
   - a decisão envolver as pontas em aberto da seção 8;
   - mudar nome ou conceito de épico;
   - surgir custo recorrente novo;
   - uma fonte exigir login, captcha ou pagamento;
   - houver tema político sensível em que a escolha editorial importa.
6. Ao final de cada sessão, deixe um resumo curto: o que foi feito, o que ficou pendente e qual é a próxima issue sugerida.

---

## 10. Faça agora

1. Leia o repositório e o trabalho de épicos que já existe.
2. Mostre um plano curto de reconciliação: o que muda, o que fica, quais conflitos há.
3. Depois da minha aprovação:
   - crie `docs/taxonomia.yaml` e as fichas `docs/epicos/01-direito-a-cidade.md` … `05-redes-humanas.md`;
   - crie `docs/ideias-em-aberto.md` com a seção 8;
   - transforme a seção 7 em issues;
   - comece pela taxonomia e pela reclassificação.

Fontes de todos os números citados: aba "Radar Cívico · Grandes temas das cidades" do doc de backlog (exportável em Markdown).
