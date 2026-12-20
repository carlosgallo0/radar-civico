# Ideias em aberto

Pontas que só o dono decide, e ideias novas que surgem no trabalho. Quem trabalha no backlog registra aqui e pergunta; não decide sozinho ([briefing, seção 9](EPICOS_E_REFERENCIAS.md#9-modo-autônomo-siga-desenvolvendo-o-backlog)).

## Pontas em aberto dos épicos

As cinco da seção 8 do [briefing dos épicos](EPICOS_E_REFERENCIAS.md#8-pontas-em-aberto-não-decida-sozinho-registre-e-me-pergunte) foram decididas pelo dono em 12/12/2026, junto de duas novas (conjuntura e variedades): ver a [ADR 0013](decisoes/0013-pontas-dos-epicos.md). Não há ponta de épico em aberto.

## Pontas novas

- **Chave da Anthropic para o Haiku.** A reclassificação com IA (item A3) e o pipeline de Referências (C11) precisam da chave e trazem custo recorrente. Até lá, os épicos saem por palavras-chave ([ADR 0012](decisoes/0012-epicos-por-palavras-chave.md)). (12/12/2026)
- **Saneamento e clima tinha pouca notícia** (3% na primeira medição). Subiu para 7% com o tempo contando para Clima; os feeds da Defesa Civil e da limpeza urbana da Prefeitura entraram. Trata Brasil e ABES foram ligadas juntas em 13/12/2026 (ver [ideias de fontes](fontes_ideias.md#para-os-épicos-12122026)). (12/12/2026)
- **O Arrudas e os rios urbanos** ([levantamento](ideias/rio-arruda.md)). Em 15/12/2026 o dono mandou ligar o Manuelzão e o CBH Rio das Velhas e pôr o tema em Ocupar a cidade e em Saneamento: feito. Falta decidir: (1) o espectro das duas fontes; (2) o que fazer com os coletivos que só têm Instagram (Aliança BH Verde, Árvore Legal, Verdejar, Bora Plantar, Levante Verde, BH em Ciclo e outros); (3) se o radar deve ter "temas acompanhados", com proposições e marcos, a começar pelo PL 932/2026. (14/12/2026)
- **A água de BH no radar** ([ideias](ideias/hidrografia.md)): mapa dos rios, estações de água e esgoto, monitor de índices e comparações. A base principal é o mapa aberto da Prefeitura (BHMap), com rios, bacias e um índice de salubridade por bacia. Falta decidir: (1) se mora numa ficha do épico Saneamento e clima ou na gaveta Dados da Economia; (2) mapa em SVG estático ou biblioteca de mapa; (3) se vale criar o cadastro na ANA para nível e vazão do Arrudas. Sugestão de começo: o placar das bacias e os rios escondidos. (15/12/2026)
- **Convivência quase não tinha notícia**, e nenhuma fonte mudava isso; em 15/12/2026 entrou em Conviver na cidade, com Ocupar a cidade ([ADR 0016](decisoes/0016-conviver-na-cidade-e-macroeconomia.md)). O caminho são as Referências e, depois, as associações de bairro. (12/12/2026)

## Ideias

- Mostrar no cartão de cada notícia por que ela caiu num épico (a palavra que achou), para o dono corrigir rápido quando o menu do átomo existir.
- **Épicos como estante de questões** (proposta de 15/12/2026; o dono respondeu "talvez, mas acho que não por enquanto"). Entre o épico e a notícia entraria a **questão**: uma pergunta concreta de BH, umas 12 no total, escolhidas pelo dono num `questoes.yaml` ("Quem paga o ônibus?", "BH aguenta a chuva deste verão?"). Cada uma teria uma página com problema, solução e política de verdade, semana a semana. O motivo: cada épico pega de 13% a 20% das notícias, largo demais para ser um assunto, e por isso o rio dos três fluxos dizia pouco. Rever quando a visão por épicos for redesenhada.
