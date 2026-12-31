# 0024. O placar da cidade: que número abre cada épico e o que mudou

**Data:** 31/12/2026

## Contexto

"BH em um minuto" saiu com uma frase por épico ([ADR 0023](0023-vereditos-com-regra.md)). O dono achou muito texto para um bater de olho, não gostou de abrir com roubo e assassinato e pediu números grandes, algo mais executivo, que mude com o tempo e dê vontade de ver o resto.

## Decisão

A gaveta fechada mostra três coisas, nesta ordem:

1. **A contagem.** Quantos números do painel pioraram, quantos pedem atenção e quantos vão bem, somando os sinais da ADR 0023. A dívida sobre a receita não conta: é a mesma regra da dívida por morador. As bolinhas de cada épico são essa contagem, separada.
2. **Um número por épico.** Cada épico tem uma fila curta, escrita à mão (`site/src/lib/placar.ts`). Abre o primeiro que **piorou**; se nenhum, o primeiro que **pede atenção**; se nenhum, o primeiro da fila. Quando ele melhora, outro toma o lugar sozinho. Crime fica no fim da fila: só abre se piorar e nada antes dele tiver piorado.
3. **O que mudou.** Até cinco números que variaram **5% ou mais**, do dado mais novo para o mais velho, um de cada épico antes de repetir algum. Não repete o que já está no placar e não mostra dado com mais de 8 meses. O valor de antes fica sempre escrito ao lado.

**Contra o que se compara**, em cada um: os preços do IBGE, com o mês anterior; o desemprego e os reservatórios, com um ano antes; dólar e juros, com um mês antes; crimes, calor e obra, com o mesmo período do ano anterior. Desemprego e chuva têm estação: comparar com o mês anterior enganaria.

As frases continuam: abrem cada épico, com o painel aberto.

## Consequências

- O IBGE e o Banco Central são pedidos com o período anterior junto (`antes`). Sem ele, o número só não aparece em "O que mudou".
- Só os reservatórios, o dólar e os juros podem mudar de uma semana para outra. A linha anda quando sai dado novo, e a data está sempre à vista.
- Um épico sem dado novo, como Redes humanas hoje, não aparece em "O que mudou".
- "Empresas abertas" é conferido à mão: sai da linha sozinho em junho de 2027, se ninguém atualizar.
