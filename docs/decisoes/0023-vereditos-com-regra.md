# 0023. Vereditos e sinais do painel, com regra escrita

**Data:** 30/12/2026

## Contexto

O painel dos épicos tinha 62 números, quase 3 mil palavras e nenhuma conclusão: quem abria via dados, e não como está a cidade. O dono pediu que os cartões ficassem enxutos, que cada épico contasse a sua história e que as soluções de outras cidades ficassem ao lado dos problemas. Dizer que algo "melhorou" é opinião editorial; sem regra, o equilíbrio (princípio 6) vira gosto.

## Decisão

**O sinal de cada número é calculado**, nunca escolhido à mão (`site/src/lib/juizo.ts`). Vale a primeira regra que couber:

1. **Meta ou lei.** Há meta oficial ou limite legal: "meta cumprida", "dentro da lei" ou "fora da meta".
2. **No tempo.** Compara com **2019**, o último ano antes da pandemia, ou com o ano medido mais perto dele. Menos de 5% de mudança é "parado". O ano preliminar não entra.
3. **Preço.** Subiu mais que a inflação da Grande BH em 12 meses: "mais caro".
4. **Brasil.** Sem história nem meta, BH contra a média do país, com a mesma folga de 5%.
5. **Distância.** Dois grupos ou lugares da cidade com 20% ou mais de diferença: "desigual".

**Sem sinal** ficam os números em que mais não é claramente bom nem ruim (casas alugadas, idosos, dólar), as contagens muito pequenas (feminicídios), os que variam com o tempo (dias de calor) e os que a fonte não explica (gente em área de inundação). Número só do Brasil diz "sem número de BH".

**O veredito** é uma frase escrita à mão para cada épico, com os sinais de que ela depende (`site/src/lib/leitura.ts`). Se um deles muda, a frase sai do ar e entram, no lugar, os títulos dos três sinais. Assim, a frase não envelhece calada.

**Os três primeiros cartões** de cada épico são um que vai bem, um que piora e um que preocupa, se houver, tirados dos cinco números escolhidos. Os outros ficam em "Ver os outros números".

**O que fica à vista** no cartão: sinal, título que conclui, número, um desenho e a ressalva que muda a conclusão. Método, comparação, as outras ressalvas, fonte e data completa vão para o "?", que abre sem script.

**Cor** só no sinal, sempre com desenho e palavra. O épico fica no ícone e na aba.

**Caso de outra cidade** só é "resultado medido" quando há número de antes e depois, com link (`resultado` e `resultado_url` em `docs/casos.yaml`). Sem isso, é "ideia".

**O que BH está fazendo** são as leis e os projetos mais novos da cidade em cada subtema, pela data. Não é elogio nem crítica.

## Consequências

- Um número novo no painel precisa de uma entrada em `leitura.ts`; sem ela, aparece com o nome e sem sinal.
- Títulos de números conferidos à mão são fixos e mudam junto com o número.
- Comparar com 2019 favorece ou prejudica quem mudou antes disso: os assassinatos caíram 59% desde 2013, o pior ano, e só 13% desde 2019. A linha ano a ano, no cartão, mostra o resto.
- Rever o ano de comparação em 2029, quando 2019 já tiver dez anos.
