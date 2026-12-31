# 0019. Mapas da água em SVG, desenhados no build

**Data:** 26/12/2026

## Contexto

O dono pediu para juntar a hidrografia ao radar ([ideias](../ideias/hidrografia.md)). A primeira camada, o placar das 98 bacias e os rios escondidos, vem de uma fonte só: o WFS aberto do BHMap, da Prefeitura. O índice de salubridade muda a cada Plano Municipal de Saneamento (de quatro em quatro anos), e o cadastro dos rios muda devagar.

## Decisão

- `pipeline/bacias.py` lê as duas camadas pelo `ClienteEducado`, simplifica os traços e grava `site/src/lib/bacias.json`, já nas coordenadas do SVG. Roda à mão, como `site/ferramentas/relevo.py`: não é coleta recorrente e não vai ao banco.
- O site desenha os mapas em SVG na hora do build (`MapaBacias.astro`), sem biblioteca de mapa nem fundo de ruas. A cor é a do épico em degraus, como no resto do painel.
- Os números do cartão saem do mesmo arquivo, para não haver um mapa e um texto que discordam.

- **Estações** (29/12/2026): a camada do estado não tem os nomes, então a lista é feita à mão em `docs/estacoes_agua.yaml`, com posição, data e link em cada uma. Um teste acusa quando a lista muda e o mapa não foi refeito.
- **Os números das bacias vêm do Plano, não da camada** (30/12/2026): a `ISA_BACIA` do BHMap não traz data e ainda tem os índices do Plano de 2020. O mapa usa o desenho dela, e os moradores e o esgoto de cada bacia vêm da tabela 4.2 do Plano 2024-2027 (`docs/isa_bacias_2024.csv`). Um teste confere a soma com o total que o Plano publica.
- **Rios na notícia** (30/12/2026): `pipeline/rios.py` marca em cada notícia os rios que ela cita, e o site acende o traço deles, de `site/src/lib/rios.json`. São poucos rios por mês, com o número no mapa e as notícias embaixo: continua sem precisar de biblioteca.

## Consequências

- Os seis mapas pesam uns 200 KB no HTML (bem menos comprimido) e não pedem nada a terceiros na visita.
- Sem zoom nem ruas. As seis estações cabem no desenho, com nome e texto embaixo. As notícias entraram sem biblioteca; reavaliar se um dia forem dezenas de rios de uma vez.
- Se o BHMap recusar a nuvem, nada quebra: o arquivo fica no repositório até a próxima carga.
