# 0021. Mapa das casas: o Contorno esquemático e a tabela das casas

**Data:** 30/12/2026

## Contexto

A gaveta Onde, da agenda cultural, tem um espaço reservado para o mapa das casas desde o pedido de 10/12 (backlog, "Mapa de BH"). Projetadas no contorno real de BH, 10 das 12 casas em destaque caem num quadrado de uns 13% da largura do mapa (Centro e Savassi): em escala, viram um borrão. As casas também não tinham coordenadas.

## Decisão

O dono escolheu, entre quatro bases (cidade com lupa, Contorno esquemático, mosaico de regionais, mapa de ruas com zoom):

- **Base:** a Avenida do Contorno desenhada grande, fora de escala. As casas de fora do Contorno ficam na borda, na direção do bairro. Casas encavaladas se afastam, com uma linha fina até o ponto real; o arranjo é calculado no build, sem zoom e sem biblioteca de mapa, como os mapas da água (ADR 0019).
- **Ícone:** híbrido. As casas em destaque têm sigla própria (um desenho da fachada pode vir depois), as outras o ícone do grupo e as pequenas um ponto. O tamanho segue o número de programas no filtro atual.
- **Clique:** filtra direto, com o mesmo "Só em…" dos botões. O balão do mouse mostra o grupo, quantos programas e o próximo.
- **Filtros de cima:** a casa sem programa no filtro fica apagada, no lugar, para o mapa não pular.

A base é `docs/casas.yaml`, feita por `pipeline/mapa_casas.py` (à mão, quando aparece casa nova). O endereço vem da agenda (`endereco` no `radar.json`) e o ponto, do BHMap: a base de endereços da Prefeitura (camada `ENDERECO`), depois o cadastro de equipamentos culturais pelo nome e, quando a rua não está na base, o meio do bairro. O arquivo é a verdade: o pipeline só preenche campo vazio e o que foi corrigido à mão fica.

## Consequências

- Na primeira carga, 101 casas de BH com ponto (90 no número exato) e 8 fora do mapa (Nova Lima, Sabará, ou "Diversos Teatros", que não é um lugar).
- A regional é a da base de endereços, que separa o Hipercentro da Centro-Sul.
- Casa nova na agenda só aparece no mapa depois de rodar o pipeline. Se faltar, ela continua na lista da gaveta, só não ganha ponto.
