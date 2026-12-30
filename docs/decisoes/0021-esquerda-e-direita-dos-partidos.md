# 0021. Esquerda e direita dos partidos vêm de cientistas políticos

Data: 30/12/2026

## Contexto

O dossiê da Câmara (`docs/modulo_camara_votos.md`, seção 9) pedia o plenário sem eixo ideológico. O dono do projeto pediu depois que a entrada da Política mostrasse esquerda, centro e direita.

## Decisão

- A posição de cada partido é a nota média de 2026 dada por 641 cientistas políticos, numa escala de 0 a 10. A fonte é Bolognesi, Ribeiro e Codato, "A Ideologia dos Partidos Políticos Brasileiros no Século XXI", publicada no SciELO Preprints (doi 10.1590/SciELOPreprints.19329), tabela 1. O Radar só copia as notas: não classifica partido nenhum.
- As sete categorias dos autores viram três campos, para leitura rápida:
  - **Esquerda:** nota abaixo de 4,5.
  - **Centro:** de 4,5 a 7. Junta o centro e a centro-direita dos autores. Hoje os 8 vereadores do centro são todos de partidos de centro-direita. Mesmo assim, o campo se chama "Centro", por decisão do dono do projeto (30/12/2026).
  - **Direita:** acima de 7, com a extrema-direita incluída.
- A nota é do partido, não de cada vereador. Desde 30/12/2026, a pedido do dono, o plenário abre por partido nessa ordem, da nota mais baixa para a mais alta, com arcos que marcam os três campos; bloco e gênero são opções. As cores dos campos são vermelho (esquerda), amarelo escuro (centro) e verde (direita), escolhidas pelo dono.
- As notas ficam em `site/src/lib/ideologia.ts`, com um teste que compara as categorias com a tabela dos autores. Trocar o arquivo quando sair a versão revisada ou a rodada de 2030.
