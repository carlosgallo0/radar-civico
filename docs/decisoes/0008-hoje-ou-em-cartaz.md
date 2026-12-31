# 0008 — O que tem dia marcado e o que está em cartaz

**Decisão (11/12/2026).** A pergunta que separa as duas listas é: "se eu perder hoje, posso ver a mesma coisa na semana que vem?". Cada evento aparece numa seção só:

- **Com dia marcado**: dura até uma semana. Inclui a temporada que ainda não estreou.
- **Em cartaz**: dura mais de uma semana e já começou, mesmo sem sessão todo dia. Quando a página do evento diz os dias ("de quinta a segunda"), o site mostra e o filtro de dia respeita; quando não diz, manda conferir.
- **Cinema**: tudo que é filme, num bloco próprio: sessões com dia e hora, independentes e outros cinemas.
- **Programação das casas**: as páginas com o mês inteiro de um lugar. Não são eventos. Se um cinema já informa sessão por sessão, a programação dele sai.
- **Carnaval**: ensaios e blocos, que se repetem por semanas.

**Por quê.** O Cine Santa Tereza, lido sessão por sessão, ocupava até duas linhas por dia da agenda, e 31 dos 70 itens de "em cartaz" eram programações, ensaios ou eventos sem data.

**Como.** A regra é `secao`, em `pipeline/cultura.py`. Depois que um evento começa, o portal só diz "Hoje até…": o dia do começo vem do que ele dizia antes, guardado em `raw_item`. Os eventos do Palácio das Artes sem data continuam em cartaz, com "data no site".

**Atualização (30/12/2026).** A regra de `secao` não mudou, mas Cinema e Carnaval deixam de ter bloco próprio no site e viram tipos da agenda, como Shows ou Teatro. Separados, o dia escolhido escondia as sessões e os ensaios daquele dia. As sessões e os ensaios de um dia só entram em "Com dia marcado"; os filmes e os ensaios de toda semana ficam no fim de "Em cartaz", para não esconder o resto. A programação do mês das casas fica só na gaveta Casas.
