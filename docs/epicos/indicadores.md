# Indicadores por épico

Quais números o Radar Cívico deve acompanhar em cada épico e subtema. É pesquisa: nada aqui está ligado ao site.

**Situação em 20/12/2026:** épico 1 pronto para revisão. Os épicos 2 a 5 esperam o ajuste do formato.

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
| 2 Saneamento e clima | a fazer | | |
| 3 IA e trabalho | a fazer | | |
| 4 Orçamento e gestão | a fazer | | |
| 5 Redes humanas | a fazer | | |

### Os mais fáceis de ligar já

A lista de 10 fecha no fim da pesquisa. Candidatos do épico 1:

1. Aluguel em 12 meses: API do IBGE, mensal, e o projeto já tem conector para essa fonte.
2. Assassinatos registrados: CSV mensal da Sejusp.
3. Roubos: CSV mensal da Sejusp, da mesma página.
4. Dinheiro da prefeitura para os ônibus: PDF mensal curto da Sumob.
5. Tempo até o trabalho: API do IBGE. É carga única, porque só muda no próximo Censo.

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

### 2.1 Moradia

| Indicador e pergunta | Último valor | Comparação justa | Por que importa |
| --- | --- | --- | --- |
| **1. Famílias pobres sem moradia adequada.** Quantas famílias precisam de outra casa ou não dão conta do aluguel? | BH: **35.862 famílias**, 19,4% das inscritas no CadÚnico; em 33.456 delas o problema é o peso do aluguel ([FJP e Urbel, dados de 2021](https://plhisbelohorizonte.com.br/wp-content/uploads/2026/04/Oficina-2-Resultados-Preliminares.pdf), preliminar) | Entre regionais: Barreiro 5.073, Venda Nova 4.757, Norte 4.375, Centro-Sul 2.970. Referência: déficit de 7,4% dos domicílios no Brasil e 506.419 moradias em Minas ([FJP, 2024](https://fjp.mg.gov.br/deficit-habitacional-recua-34-no-brasil-e-soma-5-773-983-domicilios/)) | Cobra o plano municipal de habitação. Mostra que construir casa não basta: o maior problema é pagar aluguel |
| **2. Quanto o aluguel subiu em 12 meses.** Morar está ficando mais caro que o resto? | Grande BH: **6,06%** até novembro de 2026 ([IBGE, IPCA, tabela 7060](https://sidra.ibge.gov.br/tabela/7060)) | Inflação geral da Grande BH: 5,22%. Aluguel no Brasil: 3,98% | Cobra locação social, bolsa moradia e uso de imóveis vazios |
| **3. Pessoas em situação de rua.** Quantas pessoas não têm casa nenhuma? | BH: **16.115** inscritas no CadÚnico em maio de 2026 ([Hoje em Dia, citando a UFMG](https://www.hojeemdia.com.br/minas/minas-cola-no-rio-de-janeiro-em-numero-de-pessoas-vivendo-nas-ruas-mostra-pesquisa-da-ufmg-1.1119218); não confirmado na fonte original) | BH em 2021: 9.157. O censo da prefeitura e da UFMG contou 5.344 ([Diário do Comércio, 19/6/2024](https://diariodocomercio.com.br/mm2032/censo-populacao-rua-bh-pessoas-situacao/)) | Cobra vagas de acolhimento e moradia |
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

### Em disputa: os dois lados

- **Dinheiro público nos ônibus.** A favor: a tarifa ficaria bem mais cara, e o transporte ajuda até quem não usa. Contra: o dinheiro vai para as empresas, e falta clareza sobre custo e qualidade.
- **Queda dos crimes.** O governo do estado atribui a melhora ao investimento e ao trabalho das polícias. Críticos apontam as mortes sem explicação e a migração para golpes. O dado mostra a queda dos registros, não a causa.
- **Imóveis vagos.** Um lado pede imposto maior e ocupação social. O outro lembra que parte está em venda, em reforma ou em disputa de herança.

---

## 3. Épicos 2 a 5

A fazer, depois do ajuste do formato.

---

## 4. Tabela final

Só o épico 1, por enquanto.

| Indicador | Fonte | Menor recorte | Frequência | Coleta | Prioridade |
| --- | --- | --- | --- | --- | --- |
| Mais de 1 hora até o trabalho | IBGE, Censo | Município | A cada Censo | Fácil | Alta |
| Aluguel em 12 meses | IBGE, IPCA | Grande BH | Mensal | Fácil | Alta |
| Assassinatos | Sejusp | Município | Mensal | Média | Alta |
| Roubos | Sejusp | Município | Mensal | Média | Alta |
| Dinheiro da prefeitura nos ônibus | Sumob | Município | Mensal | Média | Alta |
| Mortes no trânsito | BHTrans | Regional | Anual | Média | Alta |
| Empregos ao alcance | Ipea | Hexágono | Parado em 2019 | Fácil | Média |
| Moradores de favelas | IBGE, Censo | Favela | A cada Censo | Fácil | Média |
| Pessoas em situação de rua | CadÚnico, PBH | Município | Mensal (prevista) | Média | Média |
| Famílias sem moradia adequada | FJP e Urbel | Regional | Sem data | Difícil | Média |
| Mortes sem explicação | Atlas da Violência | Município | Anual | Difícil | Média |
| Violência contra a mulher | Sejusp | Município | Irregular | Difícil | Média |

---

## 5. Lacunas: o que BH deveria medir e não mede

- **Tempo e distância por região de moradia.** A última pesquisa de casa em casa é de 2012.
- **Déficit habitacional oficial, atual e repetido.** Há dois estudos com métodos diferentes, e o da FJP ainda é preliminar.
- **Quanto o aluguel pesa na renda de quem mora em BH,** todo ano e por regional.
- **Fila da moradia.** Não encontrei o número atual de famílias esperando pela Urbel.
- **Sensação de segurança todo ano.** A pesquisa da UFMG foi feita uma vez.
- **Crimes por bairro em formato resumido.** O arquivo com bairro traz cada ocorrência, e o Radar só deve guardar totais.

---

## 6. Decisões que dependem de você

1. **Indicador principal do épico 1.** Recomendo o tempo até o trabalho, com o aluguel ao lado para ter movimento mensal. A alternativa é a distância entre pobres e ricos no acesso a empregos (19% contra 67%), mais forte e mais velha.
2. **Arquivos no Google Drive.** A FJP (déficit por região) e a Sejusp (violência contra a mulher desde 2024) publicam lá, e o robots.txt do Drive barra o robô. Recomendo pedir os arquivos aos órgãos pela Lei de Acesso à Informação. A outra saída é você baixar à mão.
3. **Assassinatos.** Recomendo mostrar os três números juntos, mesmo ocupando mais espaço.
4. **Números que não se atualizam** (Ipea 2019, UFMG 2024). Recomendo usá-los nos infográficos, com o ano bem visível, e deixá-los fora do painel.
