# Indicadores por épico

Quais números o Radar Cívico deve acompanhar em cada épico e subtema. A primeira onda já está no site, na gaveta Números da faixa de Economia, montada em `site/src/lib/painel.ts`.

**Situação em 20/12/2026:** pesquisa avaliada pelo dono. Primeira onda no ar. As decisões dele estão na seção 9. Em 30/12/2026, os dados abertos da Prefeitura abriram caminhos novos: ver [dados da Prefeitura](dados-da-prefeitura.md).

**Como ler**

- "Meu cálculo" quer dizer que a conta foi feita aqui, com os dados da fonte indicada.
- "Não confirmado" quer dizer que não cheguei à fonte original.
- "Respondeu" quer dizer que o endereço foi testado em 20/12/2026 com o robô do projeto.
- Facilidade: **fácil** é API ou CSV estável; **média** é arquivo cujo endereço muda, ou PDF de texto simples; **difícil** é PDF de relatório, dado bloqueado ou estudo sem data para repetir.

---

## 1. Resumo

### Os 5 indicadores principais

| Épico | Indicador | Último valor | Por que este |
| --- | --- | --- | --- |
| 1 Direito à cidade | **Quem leva mais de 1 hora para chegar ao trabalho** | BH: 18,2% (Censo 2022) | Junta casa, transporte e renda num número só |
| 2 Saneamento e clima | **Quanto do esgoto é tratado** | BH: 91,76% das casas (dado de 2025) | A lei pede 90% até 2033. BH já passa, mas caiu em um ano (corrigido em 30/12/2026) |
| 3 IA e trabalho | **Desemprego** (decisão do dono; antes, vagas com carteira) | BH: 4,2% (3º trimestre de 2026) | Atualiza sozinho e tem recorte de BH. As vagas com carteira ficam no subtema até as tabelas do Drive chegarem |
| 4 Orçamento e gestão | **Quanto a cidade deve por morador, bruto e líquido** | BH: R$ 1.557 e R$ 107 (agosto de 2026) | É a sua âncora "Sua parte da dívida". Sozinho engana: precisa dos 4 sinais da seção 5.1 |
| 5 Redes humanas | **Tempo de tela dos adultos** (decisão do dono; antes, crianças que leem) | BH: 28,0% passam 3 horas ou mais do tempo livre em telas (2023) | Fala de atenção, o centro do épico. Achei o valor de BH no relatório anual do Vigitel |

### Os 10 mais fáceis de ligar já

| | Indicador | Épico | Por que é fácil |
| --- | --- | --- | --- |
| 1 | Aluguel e inflação da Grande BH | 1 e 4 | API do IBGE, mensal; o projeto já tem conector para o IBGE |
| 2 | Dívida por morador | 4 | API do Siconfi, a cada 4 meses; já há conector |
| 3 | Gasto com pessoal e limites da lei | 4 | A mesma consulta do item 2 |
| 4 | Resultado do ano e investimento | 4 | API do Siconfi, a cada 2 meses |
| 5 | Desemprego em BH, geral e de jovens | 3 | API do IBGE, trimestral, com recorte do município |
| 6 | Renda do trabalho em BH, por sexo | 3 | Idem |
| 7 | Peso das dívidas no bolso das famílias | 4 | API do Banco Central, mensal; já há conector. Só Brasil |
| 8 | Nível dos reservatórios | 2 | Página da Copasa, diária, com o número em texto |
| 9 | Dias de calor forte e de chuva forte | 2 | Arquivo anual do Inmet, com as estações de BH |
| 10 | Assassinatos e roubos | 1 | CSV mensal da Sejusp; só o endereço muda |

### O que a pesquisa mostrou

- **BH deve pouco, mas o caixa aperta.** A dívida está longe do limite. Em 2025, porém, a cidade gastou mais do que arrecadou e descumpriu a meta do ano.
- **Dois números fortes são contestados:** perda de água (78% ou 37%) e esgoto tratado (92% das casas ou 77% da água consumida). Mostrar os dois lados é obrigatório.
- **Não existe número público de quanto de BH está sob facções.** Há pistas, reunidas na seção 2.3.
- **Solidão, atenção e efeito da IA quase não têm dado de BH.** Proponho substitutos e digo onde eles falham.

---

## 2. Épico 1 · Direito à cidade

**Pergunta-guia:** todo mundo consegue viver com dignidade em BH, com casa, transporte, segurança e acesso aos recursos da cidade?

### Indicador principal: quem leva mais de 1 hora para chegar ao trabalho

**18,2% dos trabalhadores de BH** que saem de casa para trabalhar levam mais de 1 hora, só na ida. São 170 mil de 937 mil pessoas ([Censo 2022, IBGE, tabela 10331](https://sidra.ibge.gov.br/tabela/10331), meu cálculo).

**Por que ele responde à pergunta.** O tempo mostra onde a casa que cabe no bolso fica em relação ao trabalho. E a resposta a "todo mundo?" aparece quando se separa por renda:

| Renda por pessoa da casa | Levam mais de 1 hora |
| --- | --- |
| Até 1/4 de salário mínimo | 22,4% |
| De 1/4 a 1/2 | 24,7% |
| De 1/2 a 1 | 24,2% |
| De 1 a 2 | 20,7% |
| De 2 a 3 | 15,3% |
| De 3 a 5 | 10,7% |
| Mais de 5 | 6,5% |

**Comparação.** É a 5ª pior capital, depois de São Paulo (29,6%), Rio (27,9%), Salvador (22,6%) e Manaus (22,5%). Brasil: 12,2%. Curitiba: 10,8%. Porto Alegre: 12,5%. Na Grande BH, Ribeirão das Neves chega a 35,4% e Ibirité a 29,8%.

**O ponto fraco.** Só muda a cada Censo, e o IBGE ainda chama esses resultados da amostra de preliminares. Por isso sugiro mostrar ao lado um número que se mexe todo mês: o aluguel.

**Visual:** número grande com barras por renda.

**Se você quiser um principal ligado à moradia.** Mantive o tempo até o trabalho. Estas são as alternativas, com dado já em mãos:

| Alternativa | Valor | A favor | Contra |
| --- | --- | --- | --- |
| **Quem mora de aluguel** | BH: 29,6% dos domicílios em 2025; eram 19,5% em 2016. Brasil: 23,8% ([IBGE, tabela 6821](https://sidra.ibge.gov.br/tabela/6821)) | Anual, por API, e mostra uma mudança grande | Alugar não é problema em si |
| **Aluguel contra a inflação** | Grande BH: 6,06% contra 5,22% em 12 meses ([IBGE, tabela 7060](https://sidra.ibge.gov.br/tabela/7060)) | Mensal e fácil | Diz se subiu, não se cabe no bolso |
| **Famílias pobres sem moradia adequada** | BH: 35.862 ([FJP e Urbel](https://plhisbelohorizonte.com.br/wp-content/uploads/2026/04/Oficina-2-Resultados-Preliminares.pdf), dados de 2021) | É a que melhor responde à pergunta | Preliminar e sem data para repetir |
| **Déficit habitacional da Grande BH** | 115.637 moradias em 2023 ([Câmara Municipal, citando a FJP](https://www.cmbh.mg.gov.br/sites/default/files/publicacoes/2025/11/nt_74_2025_final_1.pdf)) | Conceito conhecido e repetido pela FJP | Não separa BH |
| **Moradores de favelas** | BH: 13,3% (Censo 2022) | Vai até cada favela | Favela não é sinônimo de moradia ruim |

Se for trocar, minha escolha seria **quem mora de aluguel**, com o preço do aluguel ao lado.

### 2.1 Moradia

| Indicador e pergunta | Último valor | Comparação justa | Por que importa |
| --- | --- | --- | --- |
| **1. Famílias pobres sem moradia adequada.** Quantas famílias precisam de outra casa ou não dão conta do aluguel? | BH: **35.862 famílias**, 19,4% das inscritas no CadÚnico; em 33.456 delas o problema é o peso do aluguel ([FJP e Urbel, dados de 2021](https://plhisbelohorizonte.com.br/wp-content/uploads/2026/04/Oficina-2-Resultados-Preliminares.pdf), preliminar) | Entre regionais: Barreiro 5.073, Venda Nova 4.757, Norte 4.375, Centro-Sul 2.970. Referência: déficit de 7,4% dos domicílios no Brasil e 506.419 moradias em Minas ([FJP, 2024](https://fjp.mg.gov.br/deficit-habitacional-recua-34-no-brasil-e-soma-5-773-983-domicilios/)) | Cobra o plano municipal de habitação. Mostra que construir casa não basta: o maior problema é pagar aluguel |
| **2. Quanto o aluguel subiu em 12 meses.** Morar está ficando mais caro que o resto? | Grande BH: **6,06%** até novembro de 2026 ([IBGE, IPCA, tabela 7060](https://sidra.ibge.gov.br/tabela/7060)) | Inflação geral da Grande BH: 5,22%. Aluguel no Brasil: 3,98% | Cobra locação social, bolsa moradia e uso de imóveis vazios |
| **3. Pessoas em situação de rua.** Quantas pessoas não têm casa nenhuma? | BH: **16.639** no Cadastro Único em agosto de 2026 ([arquivo da PBH](https://dados.pbh.gov.br/dataset/populacao-de-rua), lido uma vez por semana desde 30/12/2026) | BH em 2021: 9.157. O censo da prefeitura e da UFMG contou 5.344 ([Diário do Comércio, 19/6/2024](https://diariodocomercio.com.br/mm2032/censo-populacao-rua-bh-pessoas-situacao/)) | Cobra vagas de acolhimento e moradia |
| **4. Moradores de favelas.** Quanta gente vive onde a cidade chegou pela metade? | BH: **307.729 pessoas, 13,3%** ([Censo 2022, IBGE, tabela 9888](https://sidra.ibge.gov.br/tabela/9888), percentual meu) | Brasil: 8,1%. Rio: 21,7%. São Paulo: 15,1%. Porto Alegre: 13,2%. Curitiba: 6,9% | Cobra urbanização e regularização |

| Indicador | Fonte, menor recorte e frequência | Como coletar | Cuidados | Visual |
| --- | --- | --- | --- | --- |
| 1. Sem moradia adequada | FJP e Urbel. Regional e CEP. Sem data para repetir | PDF, respondeu. **Difícil** | Só conta famílias de até 3 salários mínimos no CadÚnico. Outro estudo, para a Agência RMBH, estimou **62.081** moradias em BH em 2022 ([PDF, p. 36](https://www.agenciarmbh.mg.gov.br/wp-content/uploads/2025/04/P5_R05_versao_digital.pdf)). Os métodos são diferentes: não somar nem comparar | Mapa por regional |
| 2. Aluguel | IBGE. Grande BH. Mensal | API, respondeu. **Fácil** | Mede todos os aluguéis em vigor, não só os anúncios novos, que costumam subir mais. Não mostra quanto pesa na renda | Série, com a inflação geral ao lado |
| 3. Situação de rua | CadÚnico. Município. A prefeitura prevê publicação mensal | [Página da PBH](https://dados.pbh.gov.br/dataset/populacao-de-rua) respondeu; o servidor dos arquivos falhou em parte dos testes. **Média** | Cadastro e censo medem coisas diferentes: um acumula inscrições, o outro conta quem foi encontrado. Aumento no cadastro pode ser mais gente na rua ou mais gente inscrita. O arquivo traz uma linha por pessoa: guardar só o total | Número com tendência |
| 4. Favelas | IBGE. Favela. A cada Censo | API, respondeu. **Fácil** | "Favela" não é sinônimo de moradia ruim. O IBGE mudou o nome e o critério, e comparar com 2010 pede cuidado | Mapa |

**Ficaram de fora, mas servem de apoio**

- **Casas alugadas:** 29,6% dos domicílios de BH em 2025, contra 19,5% em 2016. No Brasil, 23,8% ([IBGE, tabela 6821](https://sidra.ibge.gov.br/tabela/6821)). Anual, por API.
- **Imóveis vagos:** 109.056 em BH, 10,6% dos domicílios particulares permanentes, contra 12,6% no Brasil ([Censo 2022, tabela 4711](https://sidra.ibge.gov.br/tabela/4711), percentual meu). Vago não quer dizer abandonado: inclui imóvel à venda ou para alugar.

### 2.2 Mobilidade

| Indicador e pergunta | Último valor | Comparação justa | Por que importa |
| --- | --- | --- | --- |
| **1. Mais de 1 hora até o trabalho.** Quanto da vida fica no caminho? | BH: **18,2%** (2022). É o indicador principal, detalhado acima | Brasil: 12,2%. Curitiba: 10,8% | Cobra faixa exclusiva, metrô e moradia perto do emprego |
| **2. Mortes no trânsito.** As ruas estão matando menos? | BH: **150 mortes em 2025**, 6,21 por 100 mil ([BHTrans](https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/bhtrans/2026/sinistros-com-vitimas-em-bh-2025revisao.pdf)) | BH teve 159 em 2024 e 102 em 2019. A meta nacional é cortar a taxa pela metade entre 2020 e 2030 ([TCU sobre o Pnatrans](https://portal.tcu.gov.br/imprensa/noticias/tribunal-avalia-plano-nacional-para-reduzir-mortes-e-lesoes-no-transito)). Aplicada a BH, seria chegar a 2,2 (meu cálculo) | Cobra velocidade, fiscalização e travessia. Motociclistas são 54,7% dos mortos e pedestres, 28,0% |
| **3. Quanto a prefeitura põe nos ônibus.** Quem paga a conta, além do passageiro? | BH: **R$ 680,5 milhões em 2025** e R$ 633,1 milhões de janeiro a novembro de 2026 ([Sumob, apurações mensais](https://prefeitura.pbh.gov.br/sumob/maisonibus), minha soma) | Janeiro a novembro de 2025: R$ 623,9 milhões, alta de 1,5%. Na previsão de 2026, a prefeitura cobre 39% do custo do sistema convencional ([Sumob, informação técnica 005/2025](https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/sumob/2026/it_sumob_005_2025.pdf), percentual meu) | Cobra qualidade em troca do dinheiro público |
| **4. Empregos ao alcance de ônibus e metrô.** Onde você mora decide a que trabalho consegue chegar? | Em até 1 hora, no pico, os 20% mais pobres alcançam **19% dos empregos** de BH; os 20% mais ricos, **67%** ([Ipea, 2019](https://www.ipea.gov.br/acessooportunidades/dados/), meu cálculo) | Curitiba: 22% e 69%, pela mesma conta | Cobra linhas, integração e emprego fora do Centro |

| Indicador | Fonte, menor recorte e frequência | Como coletar | Cuidados | Visual |
| --- | --- | --- | --- | --- |
| 1. Mais de 1 hora | IBGE. Município. A cada Censo | API, respondeu. **Fácil** | Traz faixas de tempo, não a média. Só ida, só trabalho | Número e barras por renda |
| 2. Mortes no trânsito | BHTrans. Regional. Anual | PDF, respondeu. **Média** | Conta só quem morre no local ou a caminho do hospital. Somando até 30 dias depois, a taxa de 2024 sobe de 6,58 para **9,06** ([Balanço da Mobilidade, p. 85](https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/bhtrans/2026/balanco-da-mobilidade-25-ano-base-2024_210426.pdf)). A taxa também subiu porque o Censo 2022 achou menos moradores | Série |
| 3. Dinheiro nos ônibus | Sumob. Município. Mensal | 23 PDFs lidos, todos responderam. **Média** | A imprensa publicou total maior para 2025: R$ 704,7 milhões ([Estado de Minas](https://www.em.com.br/gerais/2025/12/7323649-subsidio-ao-transporte-publico-de-bh-sera-de-rs-7569-milhoes-em-2026.html)). Não consegui conciliar. A soma daqui é só a "remuneração complementar" apurada por mês | Barras por mês |
| 4. Empregos ao alcance | Ipea. Hexágonos menores que um bairro. Parado em 2019 | CSV, respondeu. **Fácil**, carga única | Dados de antes da pandemia, com população de 2010. Só conta empregos dentro de BH | Mapa |

**Tempo e distância por região de moradia: o que existe**

- **A média por região não está pronta em lugar nenhum que eu tenha encontrado.** A última pesquisa feita de casa em casa é de **2012**. Na Grande BH, a viagem durava em média 35 minutos, e 62 minutos no transporte coletivo ([relatório da OD 2012, p. 268 e 277](http://www.metropolitana.mg.gov.br/wp-content/uploads/2021/02/Relatorio-Completo-Pesquisa-OD-2012-1.pdf)).
- Dentro de BH, a viagem de coletivo passou a 59 minutos em 2012, alta de 64% sobre 2002. De carro ou moto, 30 minutos ([BHTrans, p. 96](https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/bhtrans/Diagnostico%202017.05.08.pdf)).
- A pesquisa de 2019 e 2021 usou sinais de celular. Ela mostra de onde para onde as pessoas vão, mas não achei nela tempo médio nem distância ([relatório](https://www.agenciarmbh.mg.gov.br/wp-content/uploads/2021/08/Relatorio-Matriz-OD-2019_2021-RMBH-novo.pdf)).
- **Distância casa–trabalho:** não encontrei indicador oficial publicado. O substituto honesto é o de empregos ao alcance, que mede o que a distância causa.

**Ficou de fora:** velocidade do ônibus no pico da tarde, 14,6 km/h em 2024, contra 13,9 em 2019 (Balanço da Mobilidade, acima). Bom para o infográfico.

### 2.3 Segurança

| Indicador e pergunta | Último valor | Comparação justa | Por que importa |
| --- | --- | --- | --- |
| **1. Assassinatos.** A cidade está matando menos? | BH: **305 vítimas em 2025**, 12,6 por 100 mil; 263 de janeiro a novembro de 2026 ([Sejusp](https://www.seguranca.mg.gov.br/index.php/transparencia/dados-abertos), soma e taxa minhas) | 266 no mesmo período de 2025. Em 2013 foram 736. Para comparar com capitais, usar a taxa estimada do Atlas: BH 28,0 e média das capitais 26,6, em 2024 | Cobra prevenção e investigação |
| **2. Mortes violentas sem explicação.** Dá para confiar na conta dos assassinatos? | BH: **441 homicídios "ocultos" em 2024**, 65,2% do total estimado ([Atlas da Violência 2026](https://repositorio.ipea.gov.br/bitstreams/6e855a6f-1a5d-494d-90aa-753862e10369/download)) | A taxa estimada de BH subiu 59,1% de 2023 para 2024 | Cobra investigação e troca de dados entre polícia e saúde |
| **3. Violência contra a mulher.** Dentro de casa também é seguro? | BH: **10.137 casos de janeiro a junho de 2026** ([Câmara Municipal, com dados da Sejusp](https://www.cmbh.mg.gov.br/sites/default/files/publicacoes/2026/08/ar_nt_036_2026.pdf)) | 9.418 no mesmo período de 2025, alta de 7,6% | Cobra delegacia 24 horas, abrigo e medida protetiva |
| **4. Roubos.** Dá para andar na rua com o celular? | BH: **5.112 em 2025**; 3.420 de janeiro a novembro de 2026 (Sejusp, mesma página, minha soma) | 4.712 no mesmo período de 2025, queda de 27%. Em 2019 foram 17.192 no ano | Mostra uma melhora real nos registros. Cobra que ela chegue a todos os bairros |

| Indicador | Fonte, menor recorte e frequência | Como coletar | Cuidados | Visual |
| --- | --- | --- | --- | --- |
| 1. Assassinatos | Sejusp. Município no arquivo resumido. Mensal | CSV, respondeu. **Média**: o endereço muda todo mês e precisa ser lido na página | Conta onde aconteceu, não onde a vítima morava. Não confirmado: se mortes em ação policial entram na conta | Série mensal |
| 2. Sem explicação | Ipea e FBSP. Município. Anual, com cerca de 18 meses de atraso | PDF, respondeu. **Difícil** | É estimativa estatística, não contagem. Ver o quadro abaixo | Barra dividida |
| 3. Violência contra a mulher | Sejusp. Município. Atualização irregular | Planilha de 2019 a 2023, respondeu. A de 2024 a 2026 está no Google Drive, que o robots.txt fecha ao robô. **Difícil** | Mais registros pode ser mais violência ou mais denúncia. A planilha conta vítimas (19.707 em 2023) e a Câmara fala em casos: não emendar as séries | Número com tendência |
| 4. Roubos | Sejusp. Município. Mensal | CSV, respondeu. **Média**, junto com o 1 | Só o que virou boletim. Furto e golpe ficam de fora, e parte do crime migrou para a internet | Série |

**Três números para os assassinatos de 2024, e os três estão certos**

| Quem conta | Número | O que mede |
| --- | --- | --- |
| Saúde | 235 | Mortes de moradores de BH registradas como homicídio, incluindo as causadas pela polícia |
| Polícia | 342 | Vítimas em crimes ocorridos em BH |
| Atlas, estimativa | 676 | Os 235 da saúde mais 441 mortes de causa indeterminada que parecem homicídio |

O Atlas diz que a diferença costuma vir de falha na troca de dados entre saúde e segurança, sem intenção de esconder. Recomendo mostrar os três juntos e nunca escolher um em silêncio.

**Sensação de segurança.** Existe uma medida boa, mas de uma vez só. Em 2024, a nota de insegurança em BH foi **7,62** (de 0 a 10), contra 6,13 em Minas, e 92,2% disseram ter mudado hábitos por medo ([UFMG e Sejusp](https://www.seguranca.mg.gov.br/images/0_planilhas-e-pdfs/diagnostico%20de%20segurana%20publica/CRISP_pesquisa_vitimizacao_diagnostico_digital.pdf)). Como não há data para repetir, serve ao infográfico, não ao painel. É um contraste forte: os roubos caíram muito e o medo continua alto.

**Território e facções: o que dá para saber**

**Quanto de BH está sob facções? Não encontrei número oficial público.** O que existe, do mais ao menos sólido:

| Pergunta | O que existe | Cuidado |
| --- | --- | --- |
| Quantas áreas? | O governo de Minas mapeou **26 áreas** com facções em seis cidades, entre elas BH. Na capital, cita Serra, Cabana do Pai Tomás, Vila Cemig, Morro do Papagaio e Morro das Pedras ([O Tempo, 1/6/2026](https://www.otempo.com.br/cidades/2026/6/1/governo-mapeia-26-locais-de-atuacao-do-pcc-cv-e-tcp-em-seis-cidades-de-mg)) | A lista completa é sigilosa. Não diz quantas áreas são de BH, nem quanta gente mora nelas |
| Onde há confronto? | **55 dos 85 confrontos** violentos de Minas, de janeiro de 2025 a maio de 2026, foram em BH. No estado, 86 mortos ([Estado de Minas, 27/6/2026](https://www.em.com.br/gerais/2026/06/7450033-faccoes-estendem-guerra-e-criam-franquias-em-minas-que-redefine-combate.html)) | Levantamento do jornal, não estatística oficial. Depende do que virou notícia |
| Está piorando? | Em Minas, de janeiro a maio, os confrontos passaram de **15 em 2025 para 30 em 2026**; os civis mortos, de 9 para 17 (mesma reportagem) | São poucos casos: a variação parece maior do que é |
| Quais são as mais fortes? | No mesmo levantamento: **Comando Vermelho**, 34 ações e 43 mortos; **PCC**, 13 e 17; **Terceiro Comando Puro**, 8 e 11. O resto é de grupos locais | Mede quem mais entra em confronto, não quem controla mais território. Uma área dominada por um só grupo pode ser silenciosa |
| E no Brasil? | 41,2% dos brasileiros de 16 anos ou mais dizem reconhecer facção ou milícia no bairro ([DeFato, com Datafolha e FBSP, março de 2026](https://defatoonline.com.br/68-milhoes-de-brasileiros-vivem-em-areas-sob-dominio-de-faccoes-e-milicias/)) | É percepção e não separa BH |

**Assassinato serve como sinal?** Em parte. Ele sobe quando há disputa e pode cair quando um grupo vence. Queda de assassinatos **não** prova que o território ficou livre. Recomendo:

1. No painel, manter os assassinatos e, quando der, mostrá-los por região.
2. No infográfico, usar os 55 confrontos, com a fonte e o aviso.
3. Pedir à Sejusp, pela Lei de Acesso à Informação, só dois totais: quantas das 26 áreas ficam em BH e quantas pessoas vivem nelas. Sem nomes de lugares, o sigilo alegado pesa menos.

O Radar deve citar organizações e lugares com fonte, nunca pessoas. E não chamar uma favela de "área de facção" sem dizer que a maioria ali é de moradores que sofrem com isso.

### Em disputa: os dois lados

- **Dinheiro público nos ônibus.** A favor: a tarifa ficaria bem mais cara, e o transporte ajuda até quem não usa. Contra: o dinheiro vai para as empresas, e falta clareza sobre custo e qualidade.
- **Queda dos crimes.** O governo do estado atribui a melhora ao investimento e ao trabalho das polícias. Críticos apontam as mortes sem explicação e a migração para golpes. O dado mostra a queda dos registros, não a causa.
- **Imóveis vagos.** Um lado pede imposto maior e ocupação social. O outro lembra que parte está em venda, em reforma ou em disputa de herança.

---

## 3. Épico 2 · Saneamento e clima

**Pergunta-guia:** a cidade tem água, esgoto e lixo resolvidos, e aguenta o calor e a chuva que vêm aí?

### Indicador principal: quanto do esgoto é tratado

**91,76% das casas de BH têm o esgoto coletado e tratado** ([Sinisa 2026, dados de 2025](https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/saneamento/sinisa/resultados-sinisa/2026), indicador IES0007). A lei nacional pede 90% até 2033.

> **Corrigido em 30/12/2026.** Este documento e o painel comparavam 75,95% com a meta de 90%. São contas diferentes. Os 75,95% (76,79% em 2025) são litros de esgoto tratado sobre litros de água consumida (IES2003), a conta do Trata Brasil. A ANA mede a meta por domicílio ([manual da Norma de Referência 8/2024](https://www.gov.br/ana/pt-br/assuntos/saneamento-basico/Entidades%20Reguladores/ManualOrientativoNR8.pdf)), e por essa medida BH já passa.

**Por que ele responde à pergunta.** Diz quantas casas ainda mandam o esgoto para o córrego. Bate com o índice por bacia da Prefeitura, em que cerca de 10% dos moradores estão nessa situação.

**Comparação.** Das 21 capitais com número, três passam de 90%: São Paulo (93,58%), BH e Curitiba, que o Sinisa deixa sem valor porque tem mais ligações que domicílios estimados. BH caiu de 94,40% em 2024 para 91,76%; não achei a explicação.

**Os 95% da Copasa.** Parecem ser o esgoto tratado sobre o esgoto *coletado* (IES2004): 95,87% em 2024 e 94,32% em 2025. É inferência minha; a Copasa não disse de onde tirou o número ([Metrópoles](https://www.metropoles.com/minas-gerais/bh-ocupa-um-dos-ultimos-lugares-em-ranking-nacional-de-perda-de-agua)).

**Cuidado.** Os números são preenchidos pela própria empresa. O Sinisa soma as ligações inativas; a ANA, só as ativas. No esgoto a diferença é mínima. Na água, os 96,36% do Sinisa incluem 91 mil ligações inativas.

**O ponto fraco.** É anual, sai com mais de um ano de atraso e não fala do clima. Por isso sugiro os dias de calor forte ao lado.

**Visual:** barra de progresso com a meta de 90% marcada.

### 3.1 Saneamento

| Indicador e pergunta | Último valor | Comparação justa | Por que importa |
| --- | --- | --- | --- |
| **1. Esgoto tratado.** Para onde vai o que sai da sua casa? | BH: **91,76%** das casas (2025) | Meta da lei: 90% até 2033. São Paulo: 93,58% | Cobra a Copasa, que renovou o contrato até 2073 com promessa de R$ 1,7 bilhão ([Diário do Comércio](https://diariodocomercio.com.br/economia/pbh-copasa-belo-horizonte/)) |
| **2. Água perdida no caminho.** Quanto se trata e não chega à torneira? | BH: **78,17%** pelo Sinisa (2025); **37,18%** pela mesma conta sem a "água importada", campo que a Copasa diz ter preenchido errado (Metrópoles, acima). Em 2024, 68,29% e 38,04%, e a Copasa fala em 38% | Em 2023, o mesmo sistema oficial dava 41,63% ([Sinisa 2023](https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/saneamento/sinisa/resultados-sinisa)). Curitiba: 21,59%. Meta para receber verba federal: 25% a partir de 2033 (Portaria 788/2024, das Cidades), a mesma da Copasa para a Grande BH | Água perdida entra na conta de quem paga |
| **3. Gente cujo esgoto não chega à estação.** Em que bacias? | BH: cerca de **146 mil pessoas**, 6%, com dados de 2024 ([Plano Municipal de Saneamento 2024-2027](https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/obras-e-infraestrutura/volumei_textos-pms2024_2027.pdf), minha soma de 98 bacias) | Entre bacias. Desses, 88 mil não têm nem rede; os outros 58 mil têm, mas ela despeja no córrego (corrigido em 30/12/2026: os 259 mil de antes vinham do BHMap, que ainda tem os índices de 2020). No painel, com o mapa das bacias | Aponta o córrego, e não a média |
| **4. Lixo que vai para reciclagem.** Separar adianta? | BH: cerca de **1%** da coleta das casas. São 613 toneladas por mês de recicláveis ([PBH, julho de 2025](https://prefeitura.pbh.gov.br/noticias/pbh-avalia-incremento-da-coleta-seletiva-com-apoio-da-iniciativa-privada)) e 655 mil toneladas de lixo no ano ([SLU, 2025](https://prefeitura.pbh.gov.br/slu/bh-cidade-limpa)); conta minha | 93 bairros têm alguma coleta seletiva ([PBH, 2025](https://prefeitura.pbh.gov.br/noticias/pbh-implanta-coleta-seletiva-em-mais-dois-bairros-da-capital)) | Cobra ampliação e apoio aos catadores |

| Indicador | Fonte, menor recorte e frequência | Como coletar | Cuidados | Visual |
| --- | --- | --- | --- | --- |
| 1. Esgoto tratado | Sinisa. Município. Anual | Planilhas em ZIP, `python -m pipeline.sinisa`. **Fácil** | Por domicílio, como a ANA mede a meta; não misturar com a conta por água consumida | Barra com meta; quadro das capitais |
| 2. Água perdida | Sinisa. Município. Anual | As mesmas planilhas. **Fácil** | **Não publicar 78% sozinho.** Ele supõe 24,5 mil l/s para BH, e a Grande BH inteira usa uns 15 mil ([Copasa, 2022](https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/obras-e-infraestrutura/2022-02_copasa_segurancahidrica_bvelhas.pdf)). Inclui vazamento, ligação clandestina e hidrômetro velho | Duas barras lado a lado |
| 3. Esgoto por bacia | PBH. Bacia. Sem data para repetir | Serviço de mapas, respondeu. **Fácil** | Data-base não encontrada. A soma da população passa a do Censo | Mapa das bacias |
| 4. Reciclagem | SLU. Município. Sem calendário | Página, respondeu. **Difícil** | Junta períodos diferentes. Não conta o que o catador recolhe fora do programa | Número com uma pilha |

### 3.2 Clima

| Indicador e pergunta | Último valor | Comparação justa | Por que importa |
| --- | --- | --- | --- |
| **1. Dias de calor forte.** Quantos dias passaram de 32 °C? | Pampulha: **31 dias** de janeiro a novembro de 2026; máxima de 36,6 °C ([Inmet, dados históricos](https://portal.inmet.gov.br/dadoshistoricos), minha conta) | No ano inteiro: 48 em 2025 e 59 em 2024. No Cercadinho, mais alto e aberto: 8, 8 e 13 | Cobra árvore, sombra, água e plano para ondas de calor |
| **2. Gente em área de risco.** Quem dorme com medo da chuva? | BH: pelo menos **3,6 mil pessoas** em risco geológico alto ou muito alto ([O Tempo, citando a Urbel, 6/11/2026](https://www.otempo.com.br/cidades/2026/11/6/com-desabamento-de-cortico-em-bh-sobe-para-99-numero-de-desabrigados-em-mg-no-periodo-chuvoso)) | Em janeiro, a conta citada era de 1.200 moradias ([Correio Braziliense](https://www.correiobraziliense.com.br/brasil/2026/01/7327756-bh-em-risco-geologico-onde-a-chuva-virou-sinonimo-de-medo.html)) | Cobra obra de encosta e casa nova antes da chuva |
| **3. Ruas sem árvore.** Quem mora no sol? | BH: **20,2%** dos domicílios ([Censo 2022, IBGE, tabela 9584](https://sidra.ibge.gov.br/tabela/9584)) | Brasil: 27,3%. Curitiba: 12,5%. Porto Alegre: 16,8%. BH é a 7ª melhor capital | Cobra plantio onde falta |
| **4. Água guardada.** Dá para atravessar a seca? | Sistema Paraopeba: **81,8%** em 19/12/2026 ([Copasa](https://www.copasa.com.br/wps/portal/internet/abastecimento-de-agua/nivel-dos-reservatorios)) | Serra Azul, um dos três reservatórios, está em 42,6% | Avisa cedo sobre racionamento |

| Indicador | Fonte, menor recorte e frequência | Como coletar | Cuidados | Visual |
| --- | --- | --- | --- | --- |
| 1. Calor | Inmet. Estação. Arquivo anual, renovado no ano corrente | ZIP de 90 MB, respondeu. **Fácil** | 32 °C foi escolha minha. Três anos não provam tendência. Cada estação conta uma história: nunca misturar | Calendário colorido |
| 2. Risco | Urbel. Município. Sem calendário | Notícia e audiência; a [página do programa](https://prefeitura.pbh.gov.br/urbel/pear-areas-de-risco) respondeu. **Difícil** | Um título fala em famílias e o texto, em pessoas. O IBGE chegou a 389 mil em áreas de risco, com critério bem mais largo e Censo de 2010 (não confirmado na origem) | Mapa, sem endereço de ninguém |
| 3. Árvores | IBGE. Município. A cada Censo | API, respondeu. **Fácil** | Só olha a face da rua, não quintais nem parques | Barra por capital |
| 4. Reservatórios | Copasa. Sistema. Diária | Página, respondeu. **Fácil** | Parte de BH bebe do Rio das Velhas, que não tem reservatório desse tipo | Caixa-d'água enchendo |

**Ficaram de fora, mas servem de apoio**

- **Chuva forte:** dias com 50 mm ou mais na Pampulha: 6 em 2024, 4 em 2025 e 6 até novembro de 2026 (Inmet, minha conta).
- **Ruas sem bueiro:** 35,8% dos domicílios de BH, contra 4,0% em Curitiba e 36,8% no Brasil (Censo 2022, tabela 9584). Forte para o infográfico da água.
- **Verde protegido por morador:** 25,98 m² em 2023 ([PBH](https://prefeitura.pbh.gov.br/noticias/bh-e-segunda-cidade-mais-verde-do-pais)). Inclui áreas que não são parque aberto, e a média esconde os bairros sem nada.
- **Gases do efeito estufa:** 1,601 tonelada por morador em 2021 ([inventário da PBH](https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/meio-ambiente/inventariofinal.pdf)). Dado velho.
- **Água dos ribeirões:** onde o Arrudas entra no Rio das Velhas, a qualidade foi ruim em todas as medições do período analisado pelo [Estado de Minas](https://www.em.com.br/gerais/2026/05/7427084-de-poluido-a-purificado-o-papel-dos-afluentes-nas-aguas-do-sao-francisco.html). A série do Igam, desde 1997, está no [repositório dele](http://www.repositorioigam.meioambiente.mg.gov.br/handle/123456789/405) e no painel desde 31/12/2026: de 2021 a 2025, 35 de 40 coletas na foz do Arrudas e do Onça passaram do limite de matéria orgânica.

### Em disputa: os dois lados

- **Copasa privatizada em 2026.** A favor: mais dinheiro para cumprir a meta. Contra: risco de tarifa maior e de pressa só onde dá lucro. O esgoto tratado e a tarifa vão dizer, com os anos.
- **Córregos: canalizar ou abrir.** Um lado aponta alívio rápido de enchente; o outro, que o canal leva a água mais depressa para o vizinho de baixo.

---

## 4. Épico 3 · IA e trabalho

**Pergunta-guia:** quem está crescendo, quem está perdendo e o que a IA muda no trabalho e na vida econômica de BH?

### Indicador principal: desemprego

**Decisão do dono, em 20/12/2026:** o principal passa a ser o desemprego (seção 4.2), que se atualiza sozinho. O texto abaixo, das vagas com carteira, fica como registro.

### Antes: vagas com carteira criadas ou perdidas

**BH criou 17.648 vagas com carteira de janeiro a outubro de 2026**, a maior soma de Minas. Só em outubro, perdeu 1.028 ([Metrópoles, com dados do Novo Caged](https://www.metropoles.com/minas-gerais/emprego-formal-recua-em-bh-e-contagem-enquanto-interior-de-mg-abre-vagas)).

**Por que ele responde à pergunta.** Aberto por setor, mostra quem cresce e quem perde, todo mês.

**O ponto fraco.** Só conta emprego com carteira. Não mostra quem trabalha por conta própria, nem a causa: **nenhum número daqui prova que a IA criou ou tirou uma vaga**. E as tabelas por cidade ficam no Google Drive, que o robô não acessa. Até resolver isso, o desemprego (4.2) é o substituto pronto.

**Visual:** barras por setor, para cima e para baixo.

### 4.1 IA e disrupções do trabalho

**Não existe bom indicador de BH.** O que há é nacional, e mede exposição ou uso, não efeito.

| Indicador e pergunta | Último valor | Comparação justa | Por que importa |
| --- | --- | --- | --- |
| **1. Jovens sem trabalho (substituto).** A porta de entrada está fechando? | BH, 18 a 24 anos: **8,6%** no 3º trimestre de 2026 ([IBGE, tabela 4094](https://sidra.ibge.gov.br/tabela/4094)) | Brasil: 11,1%. BH um ano antes: 15,7%. Todas as idades em BH: 4,2% | Um estudo da FGV vê os primeiros efeitos da IA justamente entre jovens. Cobra formação e primeiro emprego |
| **2. Trabalho exposto à IA.** Quantas ocupações ela pode mudar? | Brasil: **29,6%** dos ocupados, 3º trimestre de 2025; 5,2 milhões no grau mais alto ([FGV Ibre](https://blogdoibre.fgv.br/posts/inteligencia-artificial-generativa-e-mercado-de-trabalho-no-brasil-evidencias-iniciais-sobre)) | Maior no Sudeste, entre mulheres, jovens e mais escolarizados | Diz onde olhar primeiro |
| **3. Empresas que usam IA.** Já chegou ao balcão? | Brasil: **17%** das empresas em 2025 ([Cetic.br](https://cetic.br/pt/noticia/uso-de-inteligencia-artificial-por-empresas-brasileiras-avanca-e-atinge-17-aponta-pesquisa-do-cetic-br/)) | Grandes empresas: 50%. Indústrias com 100 ou mais pessoas: 41,9% em 2024 ([IBGE](https://agenciadenoticias.ibge.gov.br/agencia-noticias/2012-agencia-de-noticias/noticias/44551-de-2022-a-2024-percentual-de-empresas-industriais-utilizando-inteligencia-artificial-subiu-de-16-9-para-41-9)) | Mostra a distância entre grandes e pequenas |
| **4. Trabalho por aplicativo.** Quantos dependem da plataforma? | Brasil: **1,8 milhão** em 2025, 2,0% dos ocupados no setor privado ([IBGE](https://agenciadenoticias.ibge.gov.br/media/com_mediaibge/arquivos/ffb0b532fc6993f131b6eef6dae73bf5.pdf)) | Alta de 36,8% desde 2022. Trabalham 5,4 horas a mais por semana que os outros | Cobra proteção social e ponto de apoio |

| Indicador | Fonte, menor recorte e frequência | Como coletar | Cuidados | Visual |
| --- | --- | --- | --- | --- |
| 1. Jovens sem trabalho | IBGE. Município. Trimestral | API, respondeu. **Fácil** | Amostra pequena: em um ano foi de 15,7% a 8,6%, com 16,8% no meio. Mostrar a média de 4 trimestres. Não prova efeito da IA | Série suavizada |
| 2. Exposição | FGV, com método da OIT. Brasil. Sem calendário | Página, respondeu. **Difícil** | "Exposto" não é "ameaçado": a IA pode ajudar ou substituir. Dá para estimar BH cruzando o método com a RAIS, mas é projeto à parte | Escada de graus |
| 3. Uso nas empresas | Cetic.br e IBGE. Brasil. Anual | Páginas, responderam. **Média** | As duas pesquisas ouvem empresas de tamanhos diferentes | Barras por porte |
| 4. Aplicativos | IBGE. Grande região. Irregular (2022, 2024 e 2025) | PDF e API, responderam. **Média** | Sem recorte de Minas ou BH na tabela que abri | Número com tendência |

### 4.2 Emprego e renda

| Indicador e pergunta | Último valor | Comparação justa | Por que importa |
| --- | --- | --- | --- |
| **1. Desemprego.** Quem procura, acha? | BH: **4,2%** no 3º trimestre de 2026 ([IBGE, tabela 4099](https://sidra.ibge.gov.br/tabela/4099)) | Brasil: 5,2%. Minas: 4,0%. Curitiba: 3,4%. É o 9º menor entre as capitais. BH um ano antes: 6,1% | Cobra política de emprego e qualificação |
| **2. Renda do trabalho.** Quanto se ganha, e quem ganha menos? | BH: **R$ 5.537** por mês, em média ([IBGE, tabela 5436](https://sidra.ibge.gov.br/tabela/5436)) | Brasil: R$ 3.676. Em BH, mulheres recebem R$ 4.704 e homens, R$ 6.247: **75%** | Cobra igualdade salarial |
| **3. Vagas com carteira.** | BH: **+17.648** em 2026, até outubro. É o indicador principal | Betim: +9.626. Contagem: +7.090 | Mostra o setor que puxa e o que encolhe |
| **4. Trabalho informal.** Quantos estão sem proteção? | Minas: **35,4%** no 3º trimestre de 2026 ([IBGE, tabela 8529](https://sidra.ibge.gov.br/tabela/8529)) | Brasil: 37,5% | Cobra formalização e previdência |

| Indicador | Fonte, menor recorte e frequência | Como coletar | Cuidados | Visual |
| --- | --- | --- | --- | --- |
| 1. Desemprego | IBGE. Município. Trimestral | API, respondeu. **Fácil** | Diferenças de décimos entre capitais podem ser só da amostra. Quem desistiu de procurar não conta | Série, com o Brasil |
| 2. Renda | IBGE. Município. Trimestral | API, respondeu. **Fácil** | É média: poucos salários altos puxam para cima | Duas barras, mulheres e homens |
| 3. Vagas com carteira | Ministério do Trabalho. Município e setor. Mensal | A página e o resumo nacional responderam; as tabelas por cidade estão no Google Drive. **Difícil** | Meses anteriores são revistos | Barras por setor |
| 4. Informalidade | IBGE. Estado. Trimestral | API, respondeu. **Fácil** | Sem recorte de BH nessa tabela | Série |

### 4.3 Empresas e investimentos

| Indicador e pergunta | Último valor | Comparação justa | Por que importa |
| --- | --- | --- | --- |
| **1. Empresas abertas.** Mais gente está apostando na cidade? | BH: **29.173** de janeiro a outubro de 2026, sem contar MEI ([BH 24 Horas, com dados da Jucemg](https://bh24horas.com.br/minas-gerais/minas-gerais-abre-105-813-empresas-e-registra-saldo-positivo-de-26-110-negocios-ate-outubro/)) | 26.780 no mesmo período de 2025, alta de 8,9% | Cobra menos burocracia. Falta o outro lado: quantas fecharam em BH |
| **2. Tamanho da economia.** BH ganha ou perde espaço? | BH: **R$ 130,2 bilhões** em 2023, 1,19% do Brasil ([IBGE, tabela 5938](https://sidra.ibge.gov.br/tabela/5938), percentual meu) | Em 2018: 1,32% | Dá a régua para tudo |
| **3. Tempo para abrir empresa.** | BH: **8 horas**, 10ª colocada na tabela de capitais ([Mapa de Empresas, 2º quadrimestre de 2026](https://www.gov.br/empresas-e-negocios/pt-br/mapa-de-empresas)) | Curitiba: 3 horas. Porto Alegre: 6 horas | Depende em boa parte da prefeitura |

| Indicador | Fonte, menor recorte e frequência | Como coletar | Cuidados | Visual |
| --- | --- | --- | --- | --- |
| 1. Empresas abertas | Jucemg. Município. Mensal | Notícia da [Jucemg](https://jucemg.mg.gov.br/noticia/1200/Abertura+de+empresas+cresce+em+julho+e+Minas+supera+76+mil+novos+neg%C3%B3cios+em+2026), respondeu. **Média** | Muita empresa nova é uma pessoa só. O MEI muda tudo e vem de outra fonte | Entradas e saídas |
| 2. Economia | IBGE. Município. Anual, com 2 anos de atraso | API, respondeu. **Fácil** | Produção não é bem-estar | Série |
| 3. Tempo de abertura | Governo federal. Município. A cada 4 meses | PDF, respondeu. **Média** | Não inclui alvará demorado de atividade de risco | Relógio |

**Ficou de fora: investimentos anunciados.** Governos divulgam bilhões prometidos, sem dizer quanto saiu do papel. Não achei total separado para BH. Se um dia entrar, que seja com a pergunta "quanto já virou obra ou emprego?".

### Em disputa: os dois lados

- **IA e emprego.** Um lado vê ganho de produtividade e novas funções. O outro vê corte de vagas de entrada e pressão sobre salários. O próprio pesquisador da FGV separa exposição possível de impacto que já aconteceu.
- **Aplicativos.** Um lado valoriza a autonomia e a renda rápida. O outro aponta jornada longa e falta de proteção.

---

## 5. Épico 4 · Orçamento e gestão

**Pergunta-guia:** quem paga a conta, quanto devemos e o dinheiro público vira resultado?

### Indicador principal: quanto a cidade deve por morador

**R$ 1.557 de dívida bruta e R$ 107 de dívida líquida por morador de BH**, em agosto de 2026. São R$ 3,76 bilhões brutos; descontado o dinheiro em caixa, R$ 258,5 milhões ([Siconfi, relatório de gestão fiscal][rgf], conta minha com 2.415.451 moradores).

**Comparação.** Em Minas, a dívida é de R$ 208,9 bilhões ([Diário do Comércio, com a Fazenda de Minas, outubro de 2026](https://diariodocomercio.com.br/economia/divida-minas-gerais-208-bilhoes-deficit/)), ou **R$ 9.734** por mineiro (conta minha). No Brasil, a dívida bruta do governo geral é de **83,28% do PIB** ([Banco Central, série 13762](https://api.bcb.gov.br/dados/serie/bcdata.sgs.13762/dados/ultimos/2?formato=json)); esse total já inclui estados e municípios, então não se soma aos outros dois.

**O ponto fraco.** Dívida baixa não quer dizer cidade saudável. Por isso este número só deve aparecer junto dos 4 sinais abaixo.

**Visual:** duas pilhas por esfera, bruta e líquida.

### 5.1 Finanças públicas: a cidade está saudável?

**Resposta curta: deve pouco e cumpre os limites da lei, mas gasta mais do que arrecada e tem pouca folga de caixa.**

| Indicador e pergunta | Último valor | Comparação justa | Sinal |
| --- | --- | --- | --- |
| **1. Sobrou ou faltou no ano?** | BH: **faltaram R$ 108 milhões** em 2025. Sem contar juros e previdência, faltaram R$ 272,7 milhões ([Siconfi, 6º bimestre de 2025][rreo25]) | A meta do ano aceitava falta de R$ 77,5 milhões: passou 3,5 vezes | Vermelho |
| **2. Salários cabem na receita?** | BH: **43,13%** da receita com pessoal, agosto de 2026 ([Siconfi][pessoal]) | Alerta em 48,6%, freio em 51,3%, limite em 54%. É a 12ª menor de 26 capitais | Verde |
| **3. A dívida cabe na receita?** | BH: **1,33%** da receita, dívida líquida ([Siconfi][rgf]) | Limite: 120%. É a 10ª menor de 26 capitais. Em abril, BH tinha mais caixa que dívida: −3,10% | Verde |
| **4. Que nota o Tesouro dá?** | BH: **B+** ([Capag, posição de setembro de 2026](https://www.tesourotransparente.gov.br/ckan/dataset/capag-municipios)) | Nota A em dívida; B em poupança e em caixa. A sobra de caixa é de 2,2% da receita. Porto Alegre, Salvador e Goiânia: A+ | Amarelo |

Todos ajudam a cobrar a prefeitura e a Câmara na votação do orçamento. As cores são leitura minha: verde é dentro da lei com folga; amarelo, perto do limite ou com queda; vermelho, meta descumprida.

| Indicador | Fonte, menor recorte e frequência | Como coletar | Cuidados | Visual |
| --- | --- | --- | --- | --- |
| 1. Resultado | Siconfi. Município. A cada 2 meses | API, respondeu. **Fácil** | Há mais de um "déficit": sempre dizer qual. No meio do ano costuma sobrar, e os gastos de dezembro mudam tudo. De janeiro a outubro de 2026, sobravam R$ 469 milhões sem juros e previdência | Sobra e falta por ano |
| 2. Pessoal | Siconfi. Município. A cada 4 meses | API, respondeu. **Fácil** | Só o Executivo. Terceirizado pode ficar fora da conta | Termômetro com 3 marcas |
| 3. Dívida | Siconfi. Município. A cada 4 meses | API, respondeu. **Fácil** | O caixa varia muito no ano, e a dívida líquida junto | Termômetro |
| 4. Capag | Tesouro Nacional. Município. Algumas vezes ao ano | Planilha, respondeu; o endereço muda. **Média** | A prefeitura anunciou nota A+ em [maio de 2024](https://prefeitura.pbh.gov.br/noticias/pbh-atinge-nota-maxima-em-avaliacao-da-uniao-sobre-responsabilidade-fiscal). É de outro ano: não usar como atual | Boletim |

**Os mínimos da lei também foram cumpridos em 2025:** 23,23% dos impostos em saúde, contra 15% exigidos, e 25,21% em educação, contra 25% ([Siconfi][rreo25]). Na educação, por um triz.

### 5.2 Finanças privadas

| Indicador e pergunta | Último valor | Comparação justa | Por que importa |
| --- | --- | --- | --- |
| **1. Contas em atraso.** Quantas famílias não deram conta? | BH: **61,3%** em novembro de 2026; 27,3% dizem que não vão conseguir pagar ([Fecomércio MG](https://fecomerciomg.org.br/noticias/comprometimento-de-renda-revela-pressao-das-dividas-sobre-o-orcamento-familiar/)) | Com alguma dívida, mesmo em dia: 85,9%. As dívidas levam 34% do orçamento | Cobra renegociação e crédito justo |
| **2. Cesta básica.** Quanto do salário mínimo vai para comer? | BH: **R$ 898,12**, 59,90% do mínimo líquido, ou 121h53 de trabalho, em novembro de 2026 ([Dieese](https://www.coreconpr.gov.br/wp-content/uploads/2026/12/nacional.pdf)) | Média das 27 capitais: 115h17. São Paulo: 138h14. Em BH, alta de 26,14% em 12 meses | Cobra abastecimento, feira e restaurante popular |
| **3. Custo de vida.** BH encarece mais que o Brasil? | Grande BH: **5,22%** em 12 meses, até novembro de 2026 ([IBGE, tabela 7060](https://sidra.ibge.gov.br/tabela/7060)) | Brasil: 4,82% | Régua para salário, tarifa e aluguel |
| **4. Peso das dívidas na renda.** | Brasil: **29,02%** da renda mensal, em setembro de 2026 ([Banco Central, série 29034](https://api.bcb.gov.br/dados/serie/bcdata.sgs.29034/dados/ultimos/13?formato=json)) | Um ano antes: 27,77% | Mostra o aperto dos juros |

| Indicador | Fonte, menor recorte e frequência | Como coletar | Cuidados | Visual |
| --- | --- | --- | --- | --- |
| 1. Contas em atraso | Fecomércio MG e CNC. Município. Mensal | Página, respondeu. **Média** | A pessoa responde por conta própria. Dívida não é problema em si; atraso é | Barra em camadas |
| 2. Cesta básica | Dieese e Conab. Capital. Mensal | PDF, respondeu num site parceiro; o endereço que testei no Dieese deu erro. **Média** | Cesta de uma pessoa adulta, com itens fixos | Relógio de horas |
| 3. Custo de vida | IBGE. Grande BH. Mensal | API, respondeu. **Fácil** | Média: quem ganha menos sente mais a comida | Série |
| 4. Peso das dívidas | Banco Central. Brasil. Mensal | API, respondeu. **Fácil** | Não há recorte de BH. Só conta dívida com bancos | Série |

### 5.3 Máquina pública

| Indicador e pergunta | Último valor | Comparação justa | Por que importa |
| --- | --- | --- | --- |
| **1. Quanto vira obra.** De cada R$ 100, quanto é investimento? | BH: **R$ 3,08** em 2025, ou R$ 606,5 milhões ([Siconfi][gasto25], conta minha) | R$ 3,38 de janeiro a outubro de 2026 | Pergunta direta: sobra dinheiro para melhorar a cidade? |
| **2. Aposentadorias dos servidores.** Quanto a prefeitura completa? | BH: **faltaram R$ 1,36 bilhão** em 2025 no fundo antigo ([Siconfi][rreo25]) | O fundo novo, dos servidores mais recentes, guardou R$ 726 milhões | Conta alta e previsível, que disputa espaço com serviço |
| **3. Consulta em até 60 dias.** O dinheiro vira atendimento? | BH: **59,9%** das consultas e exames especializados, fim de 2025 ([Secretaria de Saúde, relatório de 2025][rdqa]) | 55,2% no começo do ano; meta de 65%. O sistema mudou: não comparar com 2023 | Liga gasto a resultado |
| **4. Ranking de gestão.** Como BH se sai entre as grandes? | BH: **14ª** de todas as cidades avaliadas; 35ª em instituições, 151ª em sociedade, 7ª em economia ([CLP, 2026](https://clp.org.br/wp-content/uploads/2026/08/MUNICIPIOS-Relatorio-Tecnico-do-Ranking-de-Competitividade-dos-Municipios.pdf)) | 33ª em 2025 | Aponta onde BH é fraca: o social |

| Indicador | Fonte, menor recorte e frequência | Como coletar | Cuidados | Visual |
| --- | --- | --- | --- | --- |
| 1. Investimento | Siconfi. Município. A cada 2 meses | API, respondeu. **Fácil** | Uso o gasto já entregue, não o prometido. Obra paga por outro governo fica de fora | R$ 100 em moedas |
| 2. Aposentadorias | Siconfi. Município. A cada 2 meses | API, respondeu. **Fácil** | O fundo antigo não recebe gente nova: a falta é esperada e cai com as décadas | Duas caixas |
| 3. Em 60 dias | Saúde de BH. Município. A cada 4 meses | PDF de 273 páginas, respondeu. **Difícil** | O painel foi reconfigurado em 2025. Conta o prazo até agendar, não até ser atendido | Série |
| 4. Ranking | CLP. Município. Anual | PDF, respondeu. **Média** | É de uma organização com visão própria de boa gestão. Posição muda também porque os outros mudam | Boletim |

### 5.4 Macroeconomia

Aqui BH não decide nada; sente. O que importa é a frase "e eu com isso?".

| Indicador e pergunta | Último valor | Comparação justa | Por que importa |
| --- | --- | --- | --- |
| **1. Juros básicos.** Quanto custa pegar dinheiro? | Brasil: **13,75%** ao ano, dezembro de 2026 ([Banco Central, série 432](https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados?formato=json&dataInicial=15/12/2026&dataFinal=20/12/2026)) | Inflação do Brasil: 4,82% | Prestação, aluguel, emprego e dívida pública |
| **2. Dólar.** | **R$ 5,68** em 18/12/2026 ([Banco Central, série 1](https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados/ultimos/2?formato=json)) | Na véspera: R$ 5,73 | Pão, combustível, remédio e viagem |
| **3. Minério e café.** De que Minas depende? | Minas: **46,7%** das exportações de 2026, até novembro ([FJP](https://fjp.mg.gov.br/balanca-comercial-de-mg-registra-superavit-de-us-213-bilhoes-entre-janeiro-e-novembro/)) | Minério: 24,3%, com queda de 12,7% no valor. Café: 22,4%, com queda de 11,2% | Queda do minério vira menos imposto e emprego |

| Indicador | Fonte, menor recorte e frequência | Como coletar | Cuidados | Visual |
| --- | --- | --- | --- | --- |
| 1. Juros | Banco Central. Brasil. A cada 45 dias | API, respondeu. **Fácil**, já ligada | Juro do cartão é muitas vezes maior | Degraus |
| 2. Dólar | Banco Central. Brasil. Diária | API, respondeu. **Fácil**, já ligada | Um dia não diz nada: mostrar o mês | Série |
| 3. Exportações | FJP e governo federal. Município. Mensal | Página da FJP, respondeu. **Média** | O Diário do Comércio publicou outra queda para o minério, de 15,1%. Não consegui conciliar | Barras empilhadas |

### Em disputa: os dois lados

- **Gastar mais ou segurar.** Um lado diz que BH deve pouco e pode investir. O outro lembra que falta dinheiro no fim do ano e que o caixa encolheu. Os dois estão certos sobre números diferentes.
- **Juros altos.** O Banco Central aponta a inflação. Críticos apontam o custo para emprego, famílias e governo.

[rgf]: https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rgf?an_exercicio=2026&in_periodicidade=Q&nr_periodo=2&co_tipo_demonstrativo=RGF&co_poder=E&id_ente=3106200&no_anexo=RGF-Anexo%2002
[rreo25]: https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo?an_exercicio=2025&nr_periodo=6&co_tipo_demonstrativo=RREO&id_ente=3106200&no_anexo=RREO-Anexo%2014
[pessoal]: https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rgf?an_exercicio=2026&in_periodicidade=Q&nr_periodo=2&co_tipo_demonstrativo=RGF&co_poder=E&id_ente=3106200&no_anexo=RGF-Anexo%2001
[gasto25]: https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo?an_exercicio=2025&nr_periodo=6&co_tipo_demonstrativo=RREO&id_ente=3106200&no_anexo=RREO-Anexo%2001
[rdqa]: https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/saude/2026/11-3-26_smsa_3-rdqa-2025.pdf

---

## 6. Épico 5 · Redes humanas

**Pergunta-guia:** onde e como as pessoas se encontram, aprendem e envelhecem, e como proteger a atenção humana na era da IA?

**Aviso.** É a sua prioridade e é o épico com menos dado oficial. Para solidão, confiança e atenção **não existe bom número de BH**. Onde uso um substituto, está escrito.

### Indicador principal: tempo de tela dos adultos

**28,0% dos adultos de BH** passam 3 horas ou mais por dia do tempo livre usando computador, tablet ou celular ([Vigitel 2023, tabela 33](https://www.prefeitura.sp.gov.br/cidade/secretarias/upload/saude/vigitel-brasil-2023-vigilancia-de-fatores-de-risco-e-protecao-para-doencas-cronicas-por-inquerito-telefonico%20(1).pdf), cópia do relatório do Ministério da Saúde no site da Prefeitura de São Paulo). Homens: 28,5%. Mulheres: 27,6%.

**Decisão do dono, em 20/12/2026.** Ele preferiu um número de atenção a um de escola.

**Comparação.** Entre as capitais, vai de 20,4% em Curitiba a 32,8% em Macapá; BH fica no meio. A margem de BH é de 4,6 pontos para cima ou para baixo (de 23,4% a 32,6%), então quase todas as diferenças entre capitais podem ser acaso. Nas capitais somadas, a fatia subiu de 19,2% em 2016 para 26,3% em 2024 ([Vigitel 2006–2024](https://www.gov.br/saude/pt-br/centrais-de-conteudo/publicacoes/svsa/vigitel/vigitel-brasil-2006-2024.pdf)).

**O ponto fraco.** O relatório mais novo com capitais separadas é o de 2023; o de 2024 só traz o total. É o que a pessoa diz ao telefone, e tempo de tela não separa estudo e trabalho de rolagem sem fim.

### Antes: crianças que leem ao fim do 2º ano

**68,58% das crianças da rede municipal de BH** estavam alfabetizadas em 2025. A meta era 61,33% ([PBH, com dados do MEC](https://prefeitura.pbh.gov.br/noticias/belo-horizonte-recebe-premio-do-mec-por-desempenho-em-alfabetizacao)). Ou seja: quase uma em cada três ainda não lia como deveria.

**Por que este.** Ler bem é a base da atenção, e é o único número forte do épico com meta, repetição anual e dono claro.

**Comparação.** Minas: 74%. O [Estado de Minas](https://www.em.com.br/gerais/2026/04/7389806-o-seleto-grupo-apenas-15-cidades-de-mg-chegam-ao-topo-da-alfabetizacao.html) publicou 70% para BH; a diferença pode ser por incluir escolas estaduais, o que não confirmei.

**O ponto fraco.** Não fala de encontro nem de velhice. As alternativas:

| Alternativa | Valor | A favor | Contra |
| --- | --- | --- | --- |
| **Casas com uma pessoa só** | BH: 23,0% (Censo 2022) | Fala de rede e de velhice | Morar só não é estar só. Só muda a cada Censo |
| **Mortes antes da hora** | BH: 209 por 100 mil pessoas de 30 a 69 anos (2024) | Anual e grave | É de saúde, não de convivência |
| **Agenda do Radar** | Eventos gratuitos por regional | Só o Radar teria; semanal | Mede a oferta que coletamos, não quem foi |

**Visual:** 10 crianças desenhadas, 7 com o livro aberto.

### 6.1 Conviver na cidade

| Indicador e pergunta | Último valor | Comparação justa | Por que importa |
| --- | --- | --- | --- |
| **1. Casas com uma pessoa só (substituto da solidão).** Quem vive sem companhia em casa? | BH: **23,0%**, ou 204 mil casas. Em 85 mil delas, a pessoa tem 60 anos ou mais ([Censo 2022, IBGE, tabela 9879](https://sidra.ibge.gov.br/tabela/9879)) | Brasil: 18,9%. Porto Alegre: 29,0%. Curitiba: 22,1% | Cobra centro de convivência, praça e visita domiciliar |
| **2. Cultura perto de casa.** Dá para ir a pé? | BH: só **13%** foram a algum evento no próprio bairro; 53% vão a atividades longe de onde moram ([Diário do Comércio, com a pesquisa Cultura nas Capitais](https://diariodocomercio.com.br/variedades/confira-atividades-culturais-mais-populares-belo-horizonte/)) | Foram a shows 45%, a museus 30% e a teatro 28%, acima da média do país | Cobra programação fora da Centro-Sul |
| **3. Quem não votou.** A cidade ainda decide junto? | BH: **23,6%** dos eleitores obrigados a votar faltaram no 1º turno para prefeito, em 2024. A conta oficial, 29,54%, inclui quem tem voto facultativo ([TSE, perfil do comparecimento](https://dadosabertos.tse.jus.br/dataset/comparecimento-e-abstencao-2024), meu cálculo) | Por idade, no mesmo turno: 18 anos, 14,5%; 25 a 29, 31,7%; 45 a 49, 21,5%; 60 a 64, 16,0%. No 1º turno de 2026, para presidente, a abstenção geral foi de 23,6% ([DeFato](https://apuracoes.defatoonline.com.br/2026/mg/belo-horizonte-41238)) | Sinal de confiança na política |
| **4. Quem se sente só.** | Brasil: **36,5%** se sentiram sozinhos ao menos uma vez em duas semanas ([Instituto Cactus, 2026](https://institutocactus.org.br/5a-edicao-do-panorama-da-saude-mental-traz-dados-ineditos-sobre-solidao-e-inteligencia-artificial/)) | Outra pesquisa, com outra pergunta: 41,1% ([Family Talks, 2026](https://familytalks.org/publicacoes/noticias/quatro-a-cada-dez-brasileiros-se-sentem-sozinhos-revela-pesquisa-inedita-do-family-talks-com-market-analysis)) | É a pergunta certa, sem resposta para BH |

| Indicador | Fonte, menor recorte e frequência | Como coletar | Cuidados | Visual |
| --- | --- | --- | --- | --- |
| 1. Uma pessoa só | IBGE. Município. A cada Censo | API, respondeu. **Fácil** | Muita gente mora só e vive bem acompanhada, e o contrário também | Janelas acesas num prédio |
| 2. Cultura perto | JLeiva. Município. Irregular | Notícia, respondeu. **Difícil** | 600 entrevistas em BH, feitas em 2024 | Mapa com a agenda do Radar |
| 3. Abstenção | TSE. Seção eleitoral. A cada 2 anos | A [página de dados](https://dadosabertos.tse.jus.br/dataset/comparecimento-e-abstencao-2026) respondeu; o arquivo não foi aberto. **Média** | Cadastro velho infla a conta. Comparar presidente com presidente e prefeito com prefeito | Série |
| 4. Solidão | Cactus e Family Talks. Brasil. Irregular | Páginas, responderam. **Difícil** | Pesquisas de organizações com causa própria; perguntas diferentes não se comparam | Número no infográfico |

**Um jeito melhor de calcular a abstenção.** O arquivo do TSE traz cada eleitor apto por idade, escolaridade e zona, sem nome. Somei os de BH no 1º turno de 2024:

- **Tirando quem não é obrigado a votar** (menores de 18, maiores de 70 e analfabetos), a abstenção cai de 29,5% para **23,6%**.
- **Quem mais falta tem de 25 a 34 anos** (31,7% e 31,1%). Quem vota pela primeira vez, aos 18, falta menos que todos: 14,5%.
- **O cadastro tem gente que já não está lá.** BH tem **9.031 eleitores com 100 anos ou mais**, e 99,9% deles faltaram. O Censo 2022 achou **652 moradores** dessa idade ([IBGE, tabela 9514](https://sidra.ibge.gov.br/tabela/9514)). Quem morreu ou se mudou continua contando como ausente.
- **Por escolaridade**, entre os obrigados: 19,5% com superior completo e 24,7% com fundamental incompleto. A idade pesa junto, então não dá para separar as duas coisas só com essa conta.
- **Entre as zonas eleitorais**, vai de 27,4% (zona 331) a 35,5% (zona 33). Para virar mapa, falta ligar cada zona aos bairros.

### 6.2 Aprendizado e atenção

| Indicador e pergunta | Último valor | Comparação justa | Por que importa |
| --- | --- | --- | --- |
| **1. Crianças que leem.** | Rede municipal de BH: **68,58%** (2025). É o indicador principal | Meta: 61,33%. Minas: 74% | Cobra reforço logo no começo |
| **2. Nota das escolas.** O aluno aprende e avança? | Rede municipal de BH, 2025: **6,2** até o 5º ano e **5,2** do 6º ao 9º ([Moon BH, com dados do Inep](https://moonbh.com.br/bh-news/2026/08/06/educacao-publica-bh-top-10-capitais-ideb-2025/)) | Escolas públicas do Brasil: 6,1 e 5,0. BH em 2023: 5,8 e 4,7. Entre as capitais: 8ª e 7ª | O buraco está nos anos finais |
| **3. Tempo de tela dos adultos.** Quanto da vida livre vai para o celular? | BH: **28,0%** passam 3 horas ou mais do tempo livre em telas, em 2023 (Vigitel 2023, tabela 33). É o indicador principal | Curitiba: 20,4%. Macapá: 32,8%. Capitais somadas: 26,3% em 2024, contra 19,2% em 2016 | É o mais perto de "atenção" que há em dado público |

| Indicador | Fonte, menor recorte e frequência | Como coletar | Cuidados | Visual |
| --- | --- | --- | --- | --- |
| 1. Crianças que leem | Inep e MEC. Município. Anual | Notícia da PBH e PDF do MEC por estado, responderam; não achei a planilha na página do Inep. **Média** | Prova única, aplicada pelos estados | 10 crianças |
| 2. Nota das escolas | Inep. Escola. A cada 2 anos | A [página do Inep](https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb/resultados) respondeu, sem arquivo direto à vista. **Média** | Mistura nota e aprovação. Não serve para ranquear escola sem olhar a renda dos alunos | Linha por etapa |
| 3. Telas | Ministério da Saúde. Capital. Anual, mas o recorte por capital não saiu para 2024 | PDF, respondeu. **Difícil** | Margem de 4,6 pontos em BH. Conta o que a pessoa diz. Tempo de tela não é o mesmo que atenção perdida | Relógio do dia |

**Ficou de fora: crianças e redes sociais.** A pesquisa [TIC Kids Online](https://cetic.br/pt/pesquisa/kids-online/indicadores/) é boa e anual, mas só nacional. Vale para o infográfico.

### 6.3 Vida longa

| Indicador e pergunta | Último valor | Comparação justa | Por que importa |
| --- | --- | --- | --- |
| **1. Mortes antes da hora.** Quantos morrem cedo de coração, câncer, diabetes e pulmão? | BH: **209 por 100 mil** pessoas de 30 a 69 anos, em 2024 ([Saúde de BH, p. 21][saude]) | Queda de 9,4% desde 2015. O dado de 2025 aponta mais 18% de queda, ainda provisório | Cobra prevenção, posto e cidade caminhável |
| **2. Mortes de bebês.** | BH: **10,7 por mil** nascidos, em 2024 ([Saúde de BH, p. 15 e 16][saude]) | Curitiba: 7,8. Florianópolis: 6,9. **Dentro de BH, vai de 2,0 a 20,6** conforme o território (2023) | O retrato mais duro da desigualdade na cidade |
| **3. Espera por especialista.** | BH: **59,9%** agendados em até 60 dias, fim de 2025 ([Saúde de BH, tabela 8][saude]) | 55,2% e 57,7% nos quadrimestres antes; a média do ano, 57,6%, é a do arquivo dos ODS. O sistema de marcação mudou, e 2023 não se compara. Para cirurgia, 29 mil esperavam em maio de 2025, e 36% eram de outras cidades ([O Tempo](https://www.otempo.com.br/cidades/2025/5/19/urgencias-barram-fim-da-fila-de-29-mil-pessoas-por-cirurgias-eletivas-em-bh)) | Cobra médico, exame e transparência da fila |
| **4. Quantos têm 60 anos ou mais.** A cidade está pronta? | BH: **20,0%**, ou 462 mil pessoas ([Censo 2022, IBGE, tabela 9514](https://sidra.ibge.gov.br/tabela/9514), conta minha) | Brasil: 15,8%. É a 4ª capital mais idosa | Dimensiona calçada, ônibus, cuidado e saúde |

| Indicador | Fonte, menor recorte e frequência | Como coletar | Cuidados | Visual |
| --- | --- | --- | --- | --- |
| 1. Mortes antes da hora | Saúde de BH. Município. Anual | PDF, respondeu. **Difícil** | O relatório não traz a taxa de outras capitais | Série |
| 2. Mortes de bebês | Saúde de BH e [DataSUS](http://tabnet.datasus.gov.br/cgi/deftohtm.exe?sim/cnv/inf10mg.def). 40 territórios. Anual | PDF e formulário, responderam. **Média** | Em território pequeno, um caso muda muito a taxa. O IBGE mostra outro valor, de outro ano | Mapa dos 40 territórios |
| 3. Espera | Saúde de BH. Município. A cada 4 meses | O mesmo PDF. **Difícil** | Igual ao da seção 5.3: escolher um lugar só para mostrar | Número com tendência |
| 4. 60 anos ou mais | IBGE. Município. A cada Censo | API, respondeu. **Fácil** | Envelhecer é conquista, não problema | Pirâmide |

**Ficaram de fora, mas servem de apoio**

- **Idade média ao morrer:** cerca de 72 anos em BH e 57 em Boa Vista ([Agência Brasil, 2024](https://agenciabrasil.ebc.com.br/geral/noticia/2024-03/idade-media-ao-morrer-varia-de-57-72-anos-depender-da-capital)). Depende de quantos idosos a cidade tem; não é expectativa de vida.
- **Saúde da Família:** 639 equipes no fim de 2025. A cobertura oficial mudou de 90,49% para 86,59% **só pela troca da conta** (Saúde de BH, mesmo relatório). Não usar como série.

### Em disputa: os dois lados

- **Telas.** Um lado vê dano à atenção e ao sono. O outro lembra que tela também é estudo, trabalho e contato. O tempo de uso não separa uma coisa da outra.
- **Provas e notas.** Um lado defende medir para cobrar. O outro teme a escola que só treina para a prova.

[saude]: https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/saude/2026/11-3-26_smsa_3-rdqa-2025.pdf

---

## 7. Tabela final

O asterisco no épico marca o indicador principal que proponho para ele. Prioridade **alta**: entra primeiro no painel. **Média**: bom para a faixa do épico. **Baixa**: serve ao infográfico ou espera dado melhor.

| Épico | Indicador | Fonte | Menor recorte | Frequência | Coleta | Prioridade | Subtema |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Aluguel em 12 meses | IBGE, IPCA | Grande BH | Mensal | Fácil | Alta | Moradia |
| 1 | Moradores de favelas | IBGE, Censo | Favela | A cada Censo | Fácil | Média | Moradia |
| 1 | Pessoas em situação de rua | CadÚnico, PBH | Município | Mensal (prevista) | Média | Alta | Moradia |
| 1 | Famílias sem moradia adequada | FJP e Urbel | Regional | Sem data | Difícil | Média | Moradia |
| 1* | Mais de 1 hora até o trabalho | IBGE, Censo | Município | A cada Censo | Fácil | Alta | Mobilidade |
| 1 | Dinheiro da prefeitura nos ônibus | Sumob | Município | Mensal | Média | Alta | Mobilidade |
| 1 | Mortes no trânsito | BHTrans | Regional | Anual | Média | Baixa | Mobilidade |
| 1 | Empregos ao alcance | Ipea | Hexágono | Parado em 2019 | Fácil | Alta | Mobilidade |
| 1 | Assassinatos | Sejusp | Município | Mensal | Média | Alta | Segurança |
| 1 | Roubos | Sejusp | Município | Mensal | Média | Alta | Segurança |
| 1 | Mortes sem explicação | Atlas da Violência | Município | Anual | Difícil | Média | Segurança |
| 1 | Violência contra a mulher | Sejusp | Município | Irregular | Difícil | Média | Segurança |
| 1 | Confrontos entre facções | Estado de Minas | Município | Sem data | Difícil | Baixa | Segurança |
| 2* | Esgoto tratado | Sinisa | Município | Anual | Fácil | Alta | Saneamento |
| 2 | Água perdida no caminho | Sinisa | Município | Anual | Fácil | Alta | Saneamento |
| 2 | Esgoto por bacia | PBH, BHMap | Bacia | Sem data | Fácil | Alta | Saneamento |
| 2 | Lixo reciclado | SLU | Município | Sem calendário | Difícil | Média | Saneamento |
| 2 | Dias de calor forte | Inmet | Estação | Anual, com parcial | Fácil | Alta | Clima |
| 2 | Água guardada | Copasa | Sistema | Diária | Fácil | Alta | Clima |
| 2 | Gente em área de risco | Urbel | Município | Sem calendário | Difícil | Média | Clima |
| 2 | Ruas sem árvore | IBGE, Censo | Município | A cada Censo | Fácil | Média | Clima |
| 3 | Jovens sem trabalho | IBGE, Pnad | Município | Trimestral | Fácil | Alta | IA e disrupções do trabalho |
| 3 | Empresas que usam IA | Cetic.br, IBGE | Brasil | Anual | Média | Média | IA e disrupções do trabalho |
| 3 | Trabalho exposto à IA | FGV Ibre | Brasil | Sem calendário | Difícil | Baixa | IA e disrupções do trabalho |
| 3 | Trabalho por aplicativo | IBGE, Pnad | Grande região | Irregular | Média | Baixa | IA e disrupções do trabalho |
| 3 | Vagas com carteira | Novo Caged | Município e setor | Mensal | Difícil | Alta | Emprego e renda |
| 3* | Desemprego | IBGE, Pnad | Município | Trimestral | Fácil | Alta | Emprego e renda |
| 3 | Renda do trabalho, por sexo | IBGE, Pnad | Município | Trimestral | Fácil | Alta | Emprego e renda |
| 3 | Trabalho informal | IBGE, Pnad | Estado | Trimestral | Fácil | Média | Emprego e renda |
| 3 | Empresas abertas | Jucemg | Município | Mensal | Média | Média | Empresas e investimentos |
| 3 | Tamanho da economia | IBGE | Município | Anual | Fácil | Média | Empresas e investimentos |
| 3 | Tempo para abrir empresa | Governo federal | Município | A cada 4 meses | Média | Média | Empresas e investimentos |
| 4* | Dívida por morador | Siconfi | Município | A cada 4 meses | Fácil | Alta | Finanças públicas |
| 4 | Sobrou ou faltou no ano | Siconfi | Município | A cada 2 meses | Fácil | Alta | Finanças públicas |
| 4 | Gasto com pessoal | Siconfi | Município | A cada 4 meses | Fácil | Alta | Finanças públicas |
| 4 | Dívida em relação à receita | Siconfi | Município | A cada 4 meses | Fácil | Alta | Finanças públicas |
| 4 | Nota do Tesouro | Capag | Município | Algumas vezes ao ano | Média | Média | Finanças públicas |
| 4 | Contas em atraso | Fecomércio MG | Município | Mensal | Média | Alta | Finanças privadas |
| 4 | Cesta básica | Dieese e Conab | Capital | Mensal | Média | Alta | Finanças privadas |
| 4 | Custo de vida | IBGE, IPCA | Grande BH | Mensal | Fácil | Alta | Finanças privadas |
| 4 | Peso das dívidas na renda | Banco Central | Brasil | Mensal | Fácil | Média | Finanças privadas |
| 4 | Quanto vira obra | Siconfi | Município | A cada 2 meses | Fácil | Alta | Máquina pública |
| 4 | Aposentadorias dos servidores | Siconfi | Município | A cada 2 meses | Fácil | Média | Máquina pública |
| 4 | Ranking de gestão | CLP | Município | Anual | Média | Baixa | Máquina pública |
| 4 | Juros básicos | Banco Central | Brasil | A cada 45 dias | Fácil | Média | Macroeconomia |
| 4 | Dólar | Banco Central | Brasil | Diária | Fácil | Média | Macroeconomia |
| 4 | Minério e café nas exportações | FJP | Estado | Mensal | Média | Média | Macroeconomia |
| 5 | Crianças que leem | Inep e MEC | Município | Anual | Média | Alta | Aprendizado e atenção |
| 5 | Nota das escolas | Inep | Escola | A cada 2 anos | Média | Média | Aprendizado e atenção |
| 5* | Tempo de tela dos adultos | Vigitel | Capital | Anual | Difícil | Alta | Aprendizado e atenção |
| 5 | Mortes de bebês | Saúde de BH | Território | Anual | Média | Alta | Vida longa |
| 5 | Mortes antes da hora | Saúde de BH | Município | Anual | Difícil | Alta | Vida longa |
| 5 | Espera por especialista | Saúde de BH | Município | A cada 4 meses | Difícil | Alta | Vida longa |
| 5 | 60 anos ou mais | IBGE, Censo | Município | A cada Censo | Fácil | Média | Vida longa |
| 5 | Casas com uma pessoa só | IBGE, Censo | Município | A cada Censo | Fácil | Média | Conviver na cidade |
| 5 | Quem não votou | TSE | Seção eleitoral | A cada 2 anos | Média | Média | Conviver na cidade |
| 5 | Cultura perto de casa | JLeiva | Município | Irregular | Difícil | Baixa | Conviver na cidade |
| 5 | Quem se sente só | Cactus, Family Talks | Brasil | Irregular | Difícil | Média | Conviver na cidade |

---

## 8. Lacunas: o que BH deveria medir e não mede

"Não mede" aqui quer dizer que não encontrei publicado. A última coluna traz um jeito de preencher.

| Épico | O que falta | Como dá para preencher |
| --- | --- | --- |
| 1 | **Tempo e distância por região de moradia.** A última pesquisa de casa em casa é de 2012 | Cobrar nova pesquisa da Agência RMBH |
| 1 | **Déficit habitacional oficial, atual e repetido** | Cobrar no plano municipal de habitação |
| 1 | **Quanto o aluguel pesa na renda,** todo ano e por regional | Enquete do Radar ou cálculo com o Censo |
| 1 | **Fila da moradia** | Pedido à Urbel pela Lei de Acesso à Informação |
| 1 | **Quanto do território está sob facções** | Pedido à Sejusp: só o número de áreas e de moradores em BH |
| 1 | **Sensação de segurança todo ano** | Cobrar a repetição da pesquisa da UFMG |
| 1 | **Crimes por bairro em formato resumido** | Pedir à Sejusp a tabela já somada |
| 2 | **Perda de água sem disputa** | Cobrar a correção no sistema nacional e a conta da Copasa |
| 2 | **Reciclagem de verdade,** com o que o catador recolhe | Pedido à SLU, com ajuda das cooperativas |
| 2 | **Quem morre ou adoece por calor** | Cruzar dados da Saúde com os do Inmet |
| 2 | **Qualidade da água dos ribeirões, em linguagem simples** | Pedir a série ao Igam |
| 3 | **Efeito da IA no emprego de BH** | Cruzar o método da OIT com as ocupações da RAIS. É o melhor projeto próprio do épico |
| 3 | **Investimento prometido contra entregue** | Planilha do Radar, anúncio por anúncio |
| 3 | **Empresas que fecham em BH** | Pedido à Jucemg |
| 4 | **Quanto custa cada serviço** (aluno, consulta, quilômetro de rua) | Cálculo do Radar com Siconfi e relatórios |
| 4 | **Obras atrasadas, com prazo e preço originais** | Começar pelas 10 maiores |
| 5 | **Solidão e confiança entre vizinhos** | Enquete anual do Radar, curta e sem dado pessoal |
| 5 | **Quantas horas por dia o celular toma,** em BH | Pedir ao Ministério da Saúde o recorte por capital |
| 5 | **Quem usa praça, parque e centro cultural** | Pedido à prefeitura; enquanto isso, a agenda do Radar por regional |
| 5 | **Fila da saúde por especialidade, sempre aberta** | Cobrar a publicação do painel que a prefeitura já usa por dentro |

---

## 9. Decisões

**Tomadas pelo dono em 20/12/2026**

- **Principais:** épico 1 fica com o tempo até o trabalho; épico 3 passa ao desemprego; épico 5 passa ao tempo de tela. Quem se sente só e quem não votou entram como apoio.
- **Saem da primeira onda:** mortes no trânsito. Entram: água guardada, esgoto por bacia, empregos ao alcance, pessoas em situação de rua e tempo para abrir empresa.
- **Facções:** fora por enquanto.
- **Arquivos do Google Drive:** todo dia 5, o robô abre uma issue atribuída ao dono com os links do mês (`pipeline/arquivos_do_mes.py`); o GitHub manda por e-mail. Ele baixa e arrasta os arquivos para a própria issue.
- **Pedidos pela Lei de Acesso à Informação:** para depois.

**A primeira avaliação, como estava**

1. **Principal do épico 1.** Mantive o tempo até o trabalho. Se quiser moradia, eu trocaria por quem mora de aluguel (tabela na seção 2).
2. **Principal do épico 5.** Crianças que leem é o mais sólido, mas não fala de encontro. A alternativa é casas com uma pessoa só, com o aviso de que é um substituto.
3. **Números contestados.** Recomendo publicar água perdida e esgoto tratado sempre com a versão da Copasa ao lado.
4. **Facções.** Recomendo deixar fora do painel e usar no infográfico, com fonte e aviso, até haver número oficial.
5. **Arquivos no Google Drive.** FJP, Sejusp e, agora, as tabelas do Novo Caged estão lá, e o robots.txt barra o robô. Isso pesa mais no épico 3, porque atinge o principal. Saídas: pedir os arquivos aos órgãos, você baixar à mão, ou eu testar os microdados por outro caminho oficial.
6. **Pedidos pela Lei de Acesso à Informação.** Quatro valem a pena já: facções (Sejusp), reciclagem (SLU), fila da moradia (Urbel) e empresas fechadas (Jucemg). Precisam sair no nome de alguém.
7. **Assassinatos.** Recomendo mostrar os três números juntos, mesmo ocupando mais espaço.
8. **Números que não se atualizam** (Ipea 2019, UFMG 2024, cultura 2024). Recomendo usá-los nos infográficos, com o ano bem visível, e fora do painel.
9. **Uma correção a fazer.** A ficha do épico 3 diz que 52% do emprego nas metrópoles da OCDE é muito exposto à IA. Não consegui confirmar esse número: o site da OCDE recusou o robô. Sugiro não usá-lo até achar a página.
