# 0019. Mapas da água em SVG, desenhados no build

**Data:** 26/12/2026

## Contexto

O dono pediu para juntar a hidrografia ao radar ([ideias](../ideias/hidrografia.md)). A primeira camada, o placar das 98 bacias e os rios escondidos, vem de uma fonte só: o WFS aberto do BHMap, da Prefeitura. O índice de salubridade muda a cada Plano Municipal de Saneamento (de quatro em quatro anos), e o cadastro dos rios muda devagar.

## Decisão

- `pipeline/bacias.py` lê as duas camadas pelo `ClienteEducado`, simplifica os traços e grava `site/src/lib/bacias.json`, já nas coordenadas do SVG. Roda à mão, como `site/ferramentas/relevo.py`: não é coleta recorrente e não vai ao banco.
- O site desenha os mapas em SVG na hora do build (`MapaBacias.astro`), sem biblioteca de mapa nem fundo de ruas. A cor é a do épico em degraus, como no resto do painel.
- Os números do cartão saem do mesmo arquivo, para não haver um mapa e um texto que discordam.

## Consequências

- Os mapas pesam uns 140 KB no HTML (bem menos comprimido) e não pedem nada a terceiros na visita.
- Sem zoom nem ruas. Quando houver pontos para clicar (as estações, as notícias), reavaliar uma biblioteca.
- Se o BHMap recusar a nuvem, nada quebra: o arquivo fica no repositório até a próxima carga.
