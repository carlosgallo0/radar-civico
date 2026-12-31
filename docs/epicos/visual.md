# O épico acima do eixo: opções de desenho

Reflexão de 13/12/2026, a pedido do dono: o épico deve ficar acima dos eixos, ligado às notícias, e ter um visual mais "épico" que uma linha de botões. Os esboços foram mostrados na conversa; o que foi escolhido está em [O que foi feito](#o-que-foi-feito-14122026).

## Onde o épico mora

| Opção | Como é | Ganha | Perde |
| --- | --- | --- | --- |
| **H1. Chapéu** | Uma faixa com os 5 épicos no alto, acima das faixas de Política, Economia e Cultura. Escolher um acende as três faixas ao mesmo tempo | O épico vira lente do site inteiro, com pouca mudança | A faixa de cada eixo continua mandando na página |
| **H2. Matriz** | Grade com épicos nas linhas e eixos nas colunas; cada cruzamento é um círculo do tamanho do volume da semana | Mostra de uma vez onde cada épico está quente | Abstrata para quem chega pela primeira vez |
| **H3. Página do épico** | Cada épico tem página própria: pergunta-guia, subtemas, e as três colunas (leis, notícias, agenda) com o que é dele. É a ficha de épico do briefing (B5) | É o épico de verdade "acima": tudo dele num lugar | Mais trabalho; tira o leitor da capa |

## Como ele aparece

| Opção | Ideia | Combina com |
| --- | --- | --- |
| **V1. Átomo** | Núcleo com a pergunta-guia; os subtemas orbitam como elétrons, maiores quanto mais notícias têm | Topo da página do épico (H3) |
| **V2. Tear** | As faixas verticais dos eixos, que o site já tem (Política à esquerda, Cultura à direita), cruzadas por fios horizontais dos épicos; cada cruzamento é um nó que pulsa com o volume | Capa (H1 ou H2): é o horizontal com vertical que o dono pediu |
| **V3. Constelação** | Os 5 épicos como sóis numa linha; o escolhido cresce e ganha órbita de subtemas | Substitui a linha de botões de hoje |
| **V4. Rio dos três fluxos** | Problemas (notícias), soluções (Referências e casos) e política (leis e votos) correm e se encontram numa "janela": o épico | Explica a filosofia do produto (Kingdon); bom para uma página "como ler o Radar" |

## Recomendação

1. **Capa:** H1 com V2. Os épicos sobem para uma faixa acima dos eixos e, ao escolher um, viram um fio que atravessa as três faixas, acendendo o que é dele em cada uma. Aproveita o desenho vertical que o site já tem.
2. **Página do épico:** H3 com V1. O átomo no topo; clicar num elétron filtra o subtema. Embaixo, as três colunas e o bloco "Cidades que resolvem" do épico.
3. **Movimento com freio:** a animação roda devagar e para para quem pede menos movimento no sistema (`prefers-reduced-motion`). Nunca anima a lista de notícias, só o desenho.

A troca da capa (passo 1) muda o visual: antes, etiqueta no git e link para a versão anterior, como nas outras mudanças.

## O que foi feito (14/12/2026)

O dono escolheu o chapéu (H1) e pediu para não perder a matriz (H2) nem a ideia da página do épico (H3). Gostou do rio e da constelação, nessa ordem; achou o átomo feio, e o tear é quase a matriz. Pediu também, como no Planner, um botão para ver o mesmo radar de formas diferentes, e uma visão de épicos no cabeçalho, igual à dos eixos. Versão anterior em `site-v1.9`, no ar em <https://20d3b640.radar-civico-bkk.pages.dev>.

1. **Chapéu.** Uma linha com os 5 épicos entre a barra de filtros e as faixas. Escolher um filtra notícias e leis das três faixas (a agenda de Cultura não muda) e mostra a pergunta-guia e os subtemas. Os números contam notícias e leis no lugar e período escolhidos. Na Economia ficou só "Tudo" e os grupos recolhidos (Crimes, acidentes e tempo; Outros), e a linha some quando não há grupo para escolher. Os casos de "Cidades que resolvem" seguem o chapéu. Trocar de lugar não apaga o épico: ele é uma lente acima do lugar.
2. **Duas visões, um botão.** No cabeçalho, "Eixos | Épicos". Em Eixos, tudo como antes. Em Épicos, o menu do cabeçalho troca os eixos pelos 5 épicos, cada um com a pergunta e os subtemas na caixinha, e a página troca as faixas pela visão por épicos. No celular, o botão vira dois ícones: colunas (eixos) e linhas (épicos), como na matriz.
3. **Mapa (H2), sem épico escolhido.** A matriz épico × eixo, com círculos do tamanho do volume. Clicar num épico abre o rio dele; clicar num cruzamento volta às faixas já filtradas, naquela faixa.
4. **Rio dos três fluxos (V4), com um épico escolhido.** O topo da antiga página do épico (H3): nome e pergunta-guia. Embaixo, três correntes animadas (problemas, soluções e política) que se juntam na janela; a grossura de cada uma acompanha o quanto ela leva. Depois, as três colunas: notícias do épico de todas as faixas, casos de outras cidades, e leis e projetos. A corrente para de correr para quem pede menos movimento.
5. **Endereços.** `#epicos-bh` abre o mapa; `#epicos-bh-saneamento_clima`, o rio de um épico. Dá para guardar e mandar.

6. **Abrir para dentro (26/12/2026).** O épico escolhido desliza para o começo da linha e os subtemas entram na mesma linha, em cascata. No computador, os outros épicos viram ícones; no celular, somem, e o escolhido vira o botão de voltar (`‹` e o ícone), preso à esquerda enquanto os subtemas rolam. O nome e a pergunta-guia aparecem embaixo, no lugar do "+".
7. **Fim da fila e fundo colorido (30/12/2026).** O dono não gostou de o épico aberto ficar no meio dos ícones. Agora ele vai para o fim da fila e abre uma caixa com o fundo da cor dele, que envolve os subtemas; os outros ícones se juntam à esquerda, na ordem de sempre. No celular, a caixa ocupa a largura da tela e os subtemas rolam dentro dela.
8. **Tudo numa linha (30/12/2026).** A barra fixa tinha duas linhas (lugar e busca; épicos). Agora é uma: épicos, busca e, na ponta direita, BH+, Minas, Brasil e Mundo. Período, fonte e "só em português" foram para um botão que mostra o período. A pergunta-guia e o link da ficha saíram da barra e ficam atrás de um "?", entre o épico e os subtemas. O Limpar é amarelo e diz quantos filtros há; no celular, fica na linha presa no alto. Em telas menores que 1280px, os épicos ficam em cima e o resto embaixo.
9. **A busca sobe e o topo diz o dia (30/12/2026).** A busca foi para o cabeçalho, e a barra ficou só com os épicos e, na ponta, o Limpar, os filtros das notícias e o lugar. Começar a escrever desce a página até as faixas (no celular, só com o Enter). No meio do cabeçalho, o resumo do dia: "Hoje: 14 eventos · 3 votações na Câmara". Quando a capa sai da tela, a data e a temperatura entram no lugar do "Hoje". Zero não aparece. Os eventos são os que ainda não começaram, como na lista, e o clique abre a agenda de hoje; as votações são os projetos do plenário de BH, sem os adiados e retirados. Até 1000px de largura, o resumo fica na capa, embaixo da data.

**Próximo:** a constelação (V3) no lugar dos botões do chapéu: os épicos como sóis do tamanho do volume, e o escolhido ganha a órbita dos subtemas.
