# 0009 — Em alta, sem IA

**Decisão (12/12/2026).** Os assuntos em alta saem de uma contagem de palavras feita na exportação (`pipeline/em_alta.py`), sem IA e sem custo. Na página, viram uma linha: o assunto mais citado à esquerda, maior e mais escuro, e os outros diminuindo e clareando até sumir. Embaixo de cada um, em quantas notícias aparece e um mapa de calor com um quadradinho por pedaço da janela.

**Como conta.**

- Título e linha fina, que é tudo o que o radar guarda dos veículos. Uma notícia conta uma vez, por mais que repita a palavra; o assunto precisa estar em ao menos um título, porque a linha fina sozinha traz muito ruído. A opção "só título" saiu em 12/12: não acrescentava.
- Palavras soltas, pares vizinhos ("ajuste fiscal") e trios ligados por "de" ("greve de ônibus"). Plural conta com o singular.
- Duas listas no começo do arquivo: palavras vazias (nunca contam) e genéricas (só contam dentro de uma expressão, como "governo" em "governo federal"). Verbos e particípios no plural também são genéricos. As listas se ajustam à mão.
- Uma palavra some atrás da expressão que cobre a maior parte das notícias dela ("greve" atrás de "greve de ônibus"); um nome some atrás de outro que já diz o mesmo ("Lula da Silva" atrás de "Lula").
- Janelas de 24 horas, 7 dias e 60 dias, por instância, comparadas com a janela anterior do mesmo tamanho. A seta de crescimento só aparece quando há notícias guardadas da janela anterior inteira.
- Crimes, acidentes e famosos ficam de fora: o nome de quem não é figura pública não pode virar assunto (LGPD).
- Cabem 24 assuntos por janela. Na disputa pelas vagas, um nome próprio ("Diego Sanches", "Vale", "TCE-MG") vale por uma vez e meia (14/12): sem isso, palavras comuns como "bairro" e "obras" tomavam as vagas de quem é o assunto. A lista sai na ordem das contagens de verdade. O preço: às vezes entra um pedaço de nome ("Santa", "Parque").

**Clicar num assunto (revisto em 12/12).**

- Cada assunto leva a lista das notícias em que foi contado, de qualquer data. O clique filtra exatamente essas, e não pelo texto da busca, que lê as palavras soltas, não junta plural e singular e ainda pega o nome do jornal e o crédito da foto. Leis e eventos, que o Em alta não conta, filtram pelo termo no texto.
- A janela do Em alta e o período das notícias são independentes. As notícias seguem o período escolhido lá em cima, que conta da hora em que as notícias foram lidas, como o Em alta; uma linha diz quantas são e em que faixa, com um atalho para o período da janela.
- A faixa com mais notícias do assunto se abre sozinha, e a lombada de cada faixa mostra quanto ela tem com os filtros de agora.
- Antes do clique, uma linha fina sob cada assunto, nas cores das lombadas e na proporção das notícias, diz em que faixa ele está (14/12). A frase do clique sublinha os nomes das faixas nas mesmas cores.

**Por quê.** A nuvem de palavras clássica é bonita de longe e difícil de ler: o tamanho sozinho não diz a ordem nem o número. A linha guarda a ordem, mostra o número e ocupa uma faixa só.

**Limites.** Sem saber gramática, a contagem às vezes pega uma palavra genérica; a correção é pôr a palavra numa das listas. A IA pode entrar depois só para dar nome ao assunto, uma vez por dia.
