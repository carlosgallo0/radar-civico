# Épico 4 · Orçamento e gestão

**Pergunta-guia:** quem paga a conta, quanto devemos e o dinheiro público vira resultado?

Fonte de verdade: [briefing dos épicos](../EPICOS_E_REFERENCIAS.md#épico-4--orçamento-e-gestão). Palavras-chave em [`taxonomia.yaml`](../taxonomia.yaml).

## Subtemas

| Subtema | O que cobre |
| --- | --- |
| Finanças públicas | Orçamento, dívida, receita, gastos obrigatórios, quanto custa cada política |
| Finanças privadas | Endividamento das famílias, custo de vida, renda disponível. "O bolso e o cofre" |
| Máquina pública | Quem faz o quê entre União, estado e município; quanto custa a estrutura; metrópole e consórcios; dados e IA no governo |
| Macroeconomia | Dólar, Bolsa, PIB, agro, minério, comércio exterior: a economia do país. Era "Conjuntura" até 15/12/2026 ([ADR 0016](../decisoes/0016-conviver-na-cidade-e-macroeconomia.md)) |

## Funcionalidade-âncora: "Sua parte da dívida"

A dívida pública por habitante de BH, por esfera (União, estado, município) e consolidada. A conta de padaria do dono dá uns R$ 70 mil por pessoa. Regras do briefing:

- Cada esfera com fonte oficial e data; dizer se é dívida bruta ou líquida.
- Sem dupla contagem: parte da dívida de MG é devida à própria União. Mostrar as três esferas e o consolidado, com o método numa nota curta.
- Evolução no tempo e custo de juros por habitante.
- Ao lado, o que o dinheiro financiou e o que a literatura diz sobre dívida, crescimento e gasto social, com os dois lados.

**Método decidido** ([ADR 0013](../decisoes/0013-pontas-dos-epicos.md)): dívida bruta e líquida lado a lado, em cada esfera e no consolidado; o consolidado desconta o que Minas e BH devem à União.

## Dados

Banco Central (SGS e estatísticas fiscais, endividamento das famílias), Tesouro Nacional (Siconfi), IFI do Senado, Tesouro de MG, portal da transparência da PBH, Ranking de Competitividade CLP.

## O que já existe no Radar

- Painel de contas públicas (Siconfi): termômetro, de onde vem e para onde vai o dinheiro, emendas Pix e gasto diário de BH.
- Conectores `siconfi` e `bcb` (Selic, dólar, inflação): a base de "Sua parte da dívida" e do painel de finanças das famílias.
- O backlog já pedia "dívida do Brasil em % do PIB" e "contas que respondem perguntas" ("a cidade está saudável?"): as duas passam para este épico.
