# 0021. Mapa das casas: o Contorno esquemático e a tabela das casas

**Data:** 30/12/2026. Desde 31/12/2026 o mapa tem uma vista só, a BH inteira, sem o Contorno nem o botão de tocar a semana ([abaixo](#uma-vista-só-com-as-regiões-somadas-31122026))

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
- Casa nova na agenda só aparece no mapa depois de rodar o pipeline. Se faltar, ela continua na lista da gaveta, só não ganha ponto, e a legenda do mapa avisa quantas faltam.

## O desenho (30/12/2026)

- **A avenida** vem do BHMap (camada `LOGRADOURO`) em 21 pedaços. `pipeline/contorno.py` emenda sempre o par de pontas mais perto de todos, para os dois buracos do cadastro (de 94 m e 229 m) ficarem no seu lugar, tira os bicos das alças e simplifica: sobram 26 vértices. O traço é o real, só ampliado; o norte fica para cima.
- **As casas de fora** vão para a faixa entre a avenida e a borda do quadro, na direção do ponto real. A distância além da avenida é comprimida (1 − e^(−d/2,5 km)): Santa Tereza fica perto da avenida, a Pampulha e o Barreiro na borda.
- **O arranjo** é feito na montagem do site (`site/src/lib/mapaCasas.ts`), porque o tamanho de cada casa muda com a agenda: as que encostam se afastam (a maior se mexe menos), nenhuma atravessa a avenida nem sai do quadro, e a que saiu do lugar ganha uma linha fina até o ponto real. Sem sorteio: o mesmo `radar.json` dá sempre o mesmo desenho.
- **As marcas:** sigla para as casas em destaque (de 13 a 19 de raio, pelo número de programas), o ícone do grupo para as outras com três programas ou mais, um ponto para as menores e um círculo vazio para as que só têm o link da programação. Para as siglas se lerem, o mapa ganhou mais largura na gaveta.

## A interação (30/12/2026)

- **O clique** é o mesmo dos botões da lista: a casa vira o "Só em…" lá em cima, a agenda filtra e a página desce até ela; outro clique tira. A casa que só tem o link da programação é um link e abre o site dela. Pelo teclado, Tab chega a cada casa, e Enter ou espaço escolhem.
- **Apagar pelos filtros:** a cada filtragem, `scripts/filtros.ts` conta, casa por casa, o que passa pelos filtros de agora sem contar a casa escolhida, para as outras não apagarem por isso. A casa sem nada fica apagada, mas no lugar. As que só têm o link apagam com qualquer filtro que não seja o grupo delas.
- **O anel de hoje** marca a casa com programa de dia marcado hoje, também dentro dos filtros. A exposição aberta todo dia não conta, a não ser no dia em que abre; senão, metade dos museus teria anel todo dia.
- **O balão** (`scripts/mapa-casas.ts`) mostra o nome, o bairro e a regional, quanto passa pelos filtros e quanto é hoje, o grupo e o que o clique faz. Ele fica em cima da casa, ou embaixo quando falta espaço no alto, e nunca sai do quadro.

## O mapa vivo (30/12/2026)

O dono achou o mapa estático: clicar numa casa levava para a agenda, e o mapa sumia da tela.

- **O painel da casa** abre em cima da lista, sem sair do mapa: o grupo, o bairro e a regional, o endereço com link para o OpenStreetMap, quanto passa pelos filtros, os próximos cinco programas e o botão "Ver na agenda", que desce até ela. O clique continua sendo o "Só em…": a agenda já está filtrada quando a pessoa desce. A gaveta fica parada debaixo do dedo, mesmo com a agenda acima mudando de altura.
- **As regiões filtram**: um botão para cada regional, com o número de casas acesas, e o nome das regionais de fora na faixa, na direção do meio de cada uma (`pipeline/contorno.py`, a partir do `pipeline/regioes.json`). Passar o mouse acende só as casas dela; clicar vira o chip "Região" junto dos filtros da agenda, que vale para a agenda toda. Escolher uma casa de outra região tira a região.
- **A conta em cima do mapa** muda com os filtros ("14 de 97 casas nestes filtros · 2 com programa hoje"), e a lista e o mapa se acendem juntos ao passar o mouse.
- **O que ficou para depois** está no backlog, item Cultura do Mapa de BH: BH inteira em escala, zoom, pontos de referência, a semana no mapa, o calor por regional e o celular.

## A BH inteira (30/12/2026)

A segunda vista, pelo botão "BH inteira" em cima do mapa: as dez regionais da prefeitura em escala (`pipeline/regioes.json`, 71 m por unidade do desenho), a avenida pequena no meio e cada casa no lugar real, de norte para cima. `pipeline/contorno.py` grava a vista no bloco `cidade` do `contorno.json`, na mesma rodada do desenho do Contorno.

- **As casas encolhem por fora** (a mesma marca, `MarcaDaCasa.astro`, com `scale`), para caber nas regionais. As de dentro da avenida, 35, não cabem na escala da cidade: viram a bolha do Centro, com o número das que acendem, e a bolha leva à vista do Contorno.
- **O clique numa regional dá zoom nela e filtra**: o mesmo chip "Região" dos botões. O zoom anima o `viewBox` (450 ms; sem animação para quem pede menos movimento) e para em oito vezes. De perto, as casas crescem devagar (1/√zoom), os nomes das regionais ficam do mesmo tamanho e as casas de dentro da avenida aparecem no lugar da bolha. Tirar a região volta para a cidade inteira.
- **O balão da regional** diz os moradores, quantas casas acendem nos filtros e o que o clique faz. O balão das casas agora se posiciona pela caixa da marca na tela, o que vale em qualquer zoom.
- Cada casa tem uma marca em cada vista: as contas (`filtros.ts`) contam cada casa uma vez.

## Os pontos de referência (30/12/2026)

Para a pessoa se achar antes de achar a casa. Tudo vem do BHMap (`pipeline/referencias.py`, na mesma rodada do `pipeline/contorno.py`):

- **As praças** (`PRACA`): Sete, Liberdade e Estação (a Rui Barbosa). **Os lugares** (`REFERENCIA`): Mercado Central, Rodoviária e Mineirão.
- **As avenidas** Afonso Pena e Amazonas (`LOGRADOURO`), que se cruzam na Praça Sete.
- **O metrô**: as 18 estações da Linha 1 (`ESTACAO_METRO`) e o trilho (`LINHA_METRO`), só os pedaços a até 250 m da linha entre as estações. A camada também traz pátios e duas estações da Linha 2, que ficam de fora até a conferência.
- **A Lagoa da Pampulha** (`LAGOA_PAMPULHA`): o maior polígono, o espelho d'água.

Ficam embaixo das casas, sem clique, numa cor que não disputa com elas, e a legenda diz o que é cada ícone. No Contorno entra só o que fica dentro da avenida (as linhas cortadas nela, porque fora dela a escala das casas não é a do mapa). O nome de cada ponto procura um lado livre em volta dele e, sem lado livre (o Cine Theatro Brasil fica em cima da Praça Sete), vai mais longe, com uma linha fina até o ponto. O das avenidas procura um trecho livre ao longo delas. Na BH inteira, de longe, só as linhas, os ícones e o nome da lagoa; de perto, os pontos ganham nome e os de dentro da avenida aparecem.

## A semana no mapa (31/12/2026)

Uma régua de sete dias embaixo do mapa, de hoje em diante, com uma barra e o número de casas que têm programa em cada dia. A conta é a mesma do anel de hoje (o que tem dia marcado; a exposição aberta todo dia só conta no dia em que abre), com os filtros de agora fora o do dia, e respeita a região escolhida. O fim de semana tem a barra num tom mais forte.

- **Passar por um dia** acende só as casas dele, com o anel, e a conta em cima do mapa diz "15 casas têm programa amanhã". Na BH inteira, a bolha do Centro conta as do dia.
- **O botão de tocar** passa a semana inteira, um dia a cada 0,9 s, e volta ao mapa de agora: dá para ver o fim de semana se espalhando pela cidade.
- **O clique** escolhe o dia na agenda (o de hoje é o mesmo "Hoje" dos filtros); de novo, tira. Com um dia escolhido, o anel passa a ser daquele dia, e a legenda e o balão dizem qual ("tem programa na segunda").
- No celular, o "Amanhã" vira o dia da semana, para caber.

## Perto de mim (31/12/2026)

Em cima do mapa, "A 15 min a pé de": a pessoa escolhe um bairro (os 493 da camada `BAIRRO_POPULAR` do BHMap, pelo meio de cada um), uma estação do metrô ou um ponto de referência, ou aperta "Onde estou".

- **A conta**: 15 minutos a 80 m por minuto, com as ruas 30% mais longas que a linha reta, dão uns 920 m em linha reta (`site/src/lib/mapaCasas.ts`). A distância sai da posição real da casa no quadro da BH inteira (71 m por unidade), não da posição arranjada para as casas não se encostarem.
- **O filtro**: o "perto de" é uma região feita de casas, e segue o mesmo caminho da região. O chip vira "A pé de Santa Tereza", a agenda mostra só essas casas e as contas contam só elas. Escolher uma regional ou o ✕ do chip tira. Sem nenhuma casa a 15 minutos, o ponto fica no mapa, a agenda não muda e o aviso diz qual é a mais perto e a quantos minutos.
- **O mapa** dá zoom em volta do ponto e desenha o círculo dos 15 minutos. A conta em cima diz quantas casas acendem e qual é a mais perto; o balão de cada casa diz quantos minutos se anda até ela.
- **A localização do aparelho** só é pedida no clique do botão e fica no navegador: vira um ponto no desenho (`utmDe`, do WGS 84 para UTM 23 S, e a projeção que o `pipeline/contorno.py` grava no bloco `cidade`). Não vai para servidor nenhum nem fica guardada (LGPD).

## Uma vista só, com as regiões somadas (31/12/2026)

O dono achou a BH inteira muito melhor que o Contorno e pediu para ficar só com ela, começar no Centro, somar regiões e tirar o botão de tocar a semana.

- **O Contorno saiu da página.** O que ele tinha de bom passou para a BH inteira: as siglas grandes do Centro (o mapa já começa perto dele), os nomes das praças e avenidas que desviam das casas e a linha fina até o ponto real de quem saiu do lugar. O que se perde: ver de uma vez o Centro grande e as casas de fora em volta dele, na direção do bairro. O desenho dele continua no `contorno.json` e no `pipeline/contorno.py`; o componente está no histórico do git.
- **As regiões se somam.** Cada botão, ou a regional no mapa, entra e sai da soma; "BH toda" tira todas. O mapa vai para o maior zoom em que cabem as casas das regiões escolhidas, com margem (`enquadrar`, em `site/src/lib/mapaCasas.ts`), e, a cada zoom, refaz o arranjo das casas que encostam e procura de novo o lugar dos nomes. O que não acha lugar fica sem nome. Quando o zoom fica pequeno demais para as casas de dentro da avenida, volta a bolha do Centro.
- **Hipercentro e Centro-Sul de início, sem filtrar a agenda.** O começo só aproxima o mapa: filtrar esconderia metade da programação de quem nem chegou nele. A primeira escolha da pessoa passa a filtrar a agenda, e o chip "Só em…" aparece; tirar o chip volta ao começo.
- **A casa de outra região** soma a região dela ao mapa, e a região sai junto com a casa.
- **O "A 15 min a pé de"** entra no lugar das regiões, e não se soma a elas: escolher uma regional, ou o ✕ do chip, o tira. Sem nenhuma casa a 15 minutos, o mapa mostra o ponto com "BH toda", sem filtrar.
- **A régua da semana** ficou só com os dias: passar mostra, clicar escolhe.
- **Os filtros acompanham a rolagem.** Quando os da Agenda saem da tela, voltam numa linha só, presa embaixo da barra dos épicos, na cor da faixa: "Agenda | Casas" (diz onde se está e leva até lá), o dia, a casa e as regiões escolhidas, "Só grátis" e os tipos. Vale da Agenda ao fim das Casas; nas notícias, que esses filtros não mexem, some. São os mesmos botões, em duas cópias (`FiltrosDaAgenda.astro`), e o `filtros.ts` marca as duas.

## Zoom e arrasto (31/12/2026)

- **Os gestos**: os botões + e − no canto do mapa (e o de voltar à BH inteira, quando há zoom), o Ctrl ou ⌘ com a roda, a pinça do trackpad e a dos dedos. Com zoom, o mapa se arrasta com o mouse ou com dois dedos. O zoom vai de 1 a 8 vezes, em volta do ponto debaixo do mouse ou do meio dos dedos, e o quadro não sai da cidade (`zoomEm` e `prender`, em `site/src/lib/mapaCasas.ts`).
- **A página continua rolando**: a roda sozinha e um dedo só rolam a página, como nos mapas embutidos. No mapa, uma dica diz como aproximar ("Ctrl + roda", "Use dois dedos"). Sem isso, quem rola a gaveta Casas ficaria preso no mapa, que no celular ocupa a tela.
- **O arrasto não é clique**: depois de arrastar, o soltar não escolhe a casa nem a regional que estava debaixo.
- **Enquanto anda, só o quadro muda**. Parado, as casas se arranjam para o zoom novo e os nomes voltam onde houver lugar, pelo mesmo caminho do enquadramento das regiões.
- **Um nível a mais de detalhe**: a partir de 4 vezes entram os nomes dos bairros (o meio de cada um, de `BAIRRO_POPULAR`), só onde não passam por cima de casa nem de outro nome. Os níveis de antes continuam: de longe, a bolha do Centro; de perto (2 vezes), as casas de dentro da avenida, as siglas e os pontos de referência.

## O calor por regional (31/12/2026)

- **O botão "Por morador"**, no canto do mapa, pinta cada regional pelos programas por 100 mil moradores, com os filtros da agenda de agora (dia, tipo, grátis, busca) e a cidade toda, fora o filtro de região. O número vai embaixo do nome da regional, e o balão diz quantos programas são e quanto disso é grátis. A legenda dá a menor e a maior conta e a parte grátis na cidade.
- **Por 100 mil, não por mil**: por mil, quase todas as regionais ficariam em "0,0" ou "0,1".
- **A cor vai em logaritmo**: o Hipercentro, com 24 mil moradores e muita casa, fica dezenas de vezes acima das outras; numa escala reta, todas as outras teriam a mesma cor. Sem nenhum programa, a regional fica sem cor (`calorDasRegioes`, em `site/src/lib/mapaCasas.ts`).
- **Os programas** são os mesmos que acendem as casas: os eventos no período (cada um conta uma vez na casa dele) e os filmes das salas de rua. Os moradores são os do Censo 2022 que o `pipeline/regioes.py` grava.
- Com o calor ligado, as casas recuam (ficam claras), para a cor das regionais aparecer. No celular, a legenda vai para baixo do mapa.
