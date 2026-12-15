# Filtros por épico na faixa de Economia

Plano de 12/12/2026 para trocar os filtros de tema da faixa Economia, espaço e vida por épicos e subtemas: do macro para o detalhe. Números do radar de 12/12, com a [taxonomia](../taxonomia.yaml) versão 2.

## Fase 1: feita

- **Ícones** dos 5 épicos, de traço, na cor do texto: casa (Direito à cidade), gota (Saneamento e clima), engrenagem (IA e trabalho), cofre (Orçamento e gestão), duas pessoas (Redes humanas). Ficam em [`IconeEpico.astro`](../../site/src/components/IconeEpico.astro).
- **Cartão:** cada notícia mostra, ao lado da fonte e da hora, o ícone dos épicos que achou **no título**. Os que só aparecem na linha fina (peso 0,5) entram no filtro, mas sem ícone.
- **Filtro de épico** na faixa de Economia: uma linha com os 5 épicos, cada um com ícone, nome e quantas notícias tem. Ao escolher um, abre embaixo a linha dos subtemas dele. A pergunta-guia aparece ao passar o mouse.
- Com um épico escolhido, o que estava recolhido também aparece: o alerta da Defesa Civil está em "Crimes, acidentes e tempo", mas é Clima.
- A linha de temas antiga continua embaixo, e os dois filtros se somam. "Outros" passou a ser recolhido, como você pediu.

## Fase 2: feita em 13/12/2026

Aprovada pelo dono. A linha de temas sumiu da faixa de Economia, e a de épicos assumiu o lugar dela. A versão anterior ficou na etiqueta `site-v1.7` e continua no ar em <https://da614874.radar-civico-bkk.pages.dev>.

```
[Tudo] [⌂ Direito à cidade] [💧 Saneamento e clima] [⚙ IA e trabalho] [▣ Orçamento e gestão] [⚇ Redes humanas] [Outros] [Crimes e acidentes] [Famosos]
        └ Moradia · Mobilidade · Segurança          (abre ao escolher um épico)
```

Os três últimos ficam recolhidos (borda tracejada) e só aparecem quando escolhidos. "Tudo" mostra o que tem épico. Um épico mostra tudo o que o cita, até o recolhido: o alerta de chuva, que vem com os crimes, aparece em Saneamento e clima. Na prática, "Crimes e acidentes" e "Famosos" continuam com o nome antigo do tema ("Crimes, acidentes e tempo", "Famosos").

### Para onde vai cada tema de hoje

| Tema de hoje | Notícias | Vai para | Sem épico |
| --- | ---: | --- | ---: |
| Economia | 215 | IA e trabalho (empresas, emprego), Orçamento e gestão (conjuntura, finanças) | 51 |
| Transporte | 85 | Direito à cidade › Mobilidade | 5 |
| Obras e moradia | 30 | Direito à cidade › Moradia | 9 |
| Educação | 21 | Redes humanas › Aprendizado e atenção | 3 |
| Saúde | 17 | Redes humanas › Vida longa | 1 |
| Meio ambiente | 16 | Saneamento e clima | 2 |
| Segurança | 9 | Direito à cidade › Segurança | 3 |
| Outros | 99 | Recolhido em "Outros"; 40 têm épico e aparecem nele | 59 |
| Crimes, acidentes e tempo | 175 | O tempo vai para Saneamento e clima (45); o resto, recolhido em "Crimes e acidentes" | 130 |

### O que fica de fora e como tratar

Fora as notícias recolhidas, **74 de cerca de 390 (19%)** não caíam em nenhum épico. Depois de ajustar as palavras (logística, layoff, biometano, câmeras de segurança, Enade e outras), são **57 (15%)**, e vão para "Outros". São de quatro tipos:

1. **Negócios que as palavras não pegam** ("Argo X estreia a quinta família de compactos da Fiat", prêmios de entidades empresariais). Tratamento: seguir ajustando as palavras de Empresas e investimentos, medindo com `pipeline.cobertura`, até o Haiku entrar.
2. **Obras sem cidade** (linhas de transmissão, reparos em rodovias). Vão para "Outros". Se o dono quiser, viram Máquina pública ("o dinheiro vira resultado?").
3. **Esporte, loteria e curiosidades.** Ficam em "Outros", recolhido, como decidido.
4. **Memória e identidade de BH** ("BH 129 anos: o arraial muito antes da capital"). Hoje vão para "Outros". Um subtema "Memória da cidade" em Redes humanas resolveria, mas muda o épico: só com o seu ok.

O que nunca deve sumir: "Outros" continua com contagem e um clique de distância. Nenhuma notícia sai do Radar por não ter épico.

## Fase 3 e adiante

- **Política:** mantém casas legislativas e blocos do Mundo, que são instituições, não temas. Os épicos entram como ícone e, depois, como filtro secundário.
- **Cultura:** quase toda em Ocupar a cidade. O filtro por épico não ajuda lá; a agenda tem os seus.
- **Menus dos eixos e ficha do épico** (B5 e B8 do backlog): clicar num épico abre a página dele, com pergunta-guia, subtemas, notícias de todas as faixas e, mais adiante, Referências.
- Quando o Haiku entrar, os 19% sem épico tendem a cair, e o peso deixa de ser só título ou linha fina.
