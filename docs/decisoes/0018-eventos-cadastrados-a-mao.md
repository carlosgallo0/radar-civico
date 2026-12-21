# 0018. Eventos cadastrados à mão

**Data:** 20/12/2026

## Contexto

Algumas casas, como o Forno da Saudade, só divulgam a agenda no Instagram, que o robô não lê (só pela API oficial, ainda não ligada). O dono vê o post e quer o evento no site.

## Decisão

O dono confere o evento e ele entra em `docs/agenda_a_mao.yaml`, com data, hora, casa, categoria e o link de onde veio. O `exportar` junta esses eventos à agenda, com a mesma regra das casas: se a agenda da cidade já traz o mesmo evento (mesma casa, mesmo dia e mesma hora), vale o dela. Cada evento some sozinho do site quando a data passa.

Só entra o que o dono conferiu. Do post, guardamos o mesmo que de um veículo: título, data, local e link, sem a imagem.

## Consequências

- Mudar o arquivo refaz o site (está nos caminhos do workflow Site).
- O arquivo não vai ao banco: é a fonte de verdade, como o `fontes_iniciais.yaml`.
- Quando a API do Instagram estiver ligada, o que vier por ela substitui o cadastro à mão.
