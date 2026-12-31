# A água de BH no radar: mapa, estações, índices e comparações

Ideias de 15/12/2026, a pedido do dono: juntar no radar o mapa dos rios, as estações de tratamento de água e de esgoto, um monitor de índices e comparações com outras cidades. Vem do [levantamento do Arrudas](rio-arruda.md). Tudo cabe no épico **Saneamento e clima**, e a parte dos rios também em **Ocupar a cidade**.

Nada aqui foi construído. Antes de propor, testei cada base com o `ClienteEducado` (robots.txt e Crawl-delay), do computador local.

## O que já existe e dá para usar

**O achado principal é o mapa da Prefeitura.** O BHMap (IDE-BHGEO, da Prodabel) tem um serviço WFS aberto em `https://bhmap.pbh.gov.br/v2/api/idebhgeo/wfs`, que o robots.txt permite e que devolve GeoJSON. As camadas que interessam:

| Camada | O que tem | Quantos |
|---|---|---|
| `CURSO_DAGUA` | Rios e córregos, com nome, tipo de canal (leito natural, canal aberto, canal fechado, não cadastrado) e faixa de APP | 4.534 trechos |
| `BACIA_HIDROGRAFICA`, `SUBBACIA_HIDROGRAFICA`, `BACIA_HIDROGRAFICA_ELEMENTAR` | As bacias, das grandes às elementares | 4 grandes |
| `ISA_BACIA`, `ISA_SUB_BACIA` | **Índice de Salubridade Ambiental** por bacia: população, cobertura de água (IAB), coleta de esgoto (ICE), interceptação (IIE), coleta de lixo (ICL), gente em mancha de inundação (IDR) e o ISA final, de 0 a 1 | 98 bacias, 256 sub-bacias |
| `AREA_RISCO_INUNDACAO` | Manchas de risco de inundação | 362 áreas |
| `NASCENTE`, `INDICE_QUALIDADE_NASCENTES` | Nascentes cadastradas e uma nota de qualidade de cada uma | 1.525 e 1.250 |
| `ESTACAO_HIDROMETEOROLOGICA` | Onde ficam os pluviômetros e os medidores de nível da Prefeitura (só o lugar, sem as medições) | 37 |
| `REDE_AGUA`, `REDE_ESGOTO`, `REDE_MICRODRENAGEM` | As redes. Pesadas; para o radar, só como contexto | — |

As coordenadas vêm em SIRGAS 2000 / UTM 23S (EPSG:31983). Os textos de algumas camadas vêm em Latin-1.

**Dois números que saem só dessa base** (contas minhas, a conferir antes de publicar):

- BH tem cerca de **900 km de cursos d'água** cadastrados. **30% correm em canal fechado**, debaixo de avenidas, e só 29% em leito natural. Outros 30% estão como "não cadastrado", então a parte escondida pode ser maior.
- Pelo ISA, **cerca de 260 mil pessoas moram onde o esgoto não é interceptado**, ou seja, não chega a uma estação de tratamento. Desses, 128 mil não têm rede coletora; os outros 132 mil têm, mas ela cai no córrego. (Corrigido em 26/12/2026: a primeira versão somava as 128 mil por fora. Na Prefeitura, "sem interceptação" inclui quem não tem rede.) As bacias com mais gente nessa situação são as dos córregos Bonsucesso (31 mil), Nado (23 mil) e Embira (18 mil). A soma das bacias dá 2,5 milhões de habitantes, mais do que o Censo 2022 conta (2,3 milhões). **Corrigido em 30/12/2026:** a camada do BHMap ainda tem os índices do Plano de 2020. O Plano 2024–2027, com o Censo de 2022, dá **146 mil pessoas** sem o esgoto na estação, 88 mil delas sem rede, e as bacias com mais gente assim são a do Embira (18 mil), as do Onça, somadas, e a do Jatobá (8 mil).

**Outras bases:**

| Base | O que dá | Acesso | Situação |
|---|---|---|---|
| IDE-Sisema (Semad/MG), camada `ide_0603_mg_ete_pto` | As ETEs licenciadas de Minas, com município, fase e situação da licença | WFS em `geoserver.meioambiente.mg.gov.br/IDE/ows`, GeoJSON | Funciona. São 416 ETEs, 4 em BH, **sem nome**: o nome e a capacidade precisam vir de outro lugar |
| SINISA (Ministério das Cidades), sucessor do SNIS | Água, esgoto, perdas e investimento por município e prestador, uma vez por ano | Planilhas `.xlsx` e `.zip` na página do SINISA; permite reproduzir citando a fonte | **Ligado em 30/12/2026** (`pipeline/sinisa.py`). Dados de 2025, publicados em 18/12/2026 |
| Igam, "dados primários de qualidade das águas" | IQA e outros índices nos pontos do Projeto Águas de Minas, desde 1997. Pontos trimestrais, e mensais na calha do Rio das Velhas | Serviço em mg.gov.br e Portal InfoHidro | **No ar** (31/12/2026): as planilhas estão no [repositório do Igam](http://www.repositorioigam.meioambiente.mg.gov.br/handle/123456789/405). Trazem a DBO, e não o IQA pronto |
| ANA, SAR (acompanhamento de reservatórios) | Volume dos reservatórios do Sistema Paraopeba (Rio Manso, Serra Azul, Vargem das Flores) | `ana.gov.br/sar`, com planilhas | **Ligado em 30/12/2026** (`connectors/ana_sar.py`): API aberta, volume diário, com um ou dois dias de atraso |
| ANA, telemetria e HidroWeb | Nível e vazão de estações fluviométricas | Webservice | A lista de estações não respondeu no tempo; a API nova do HidroWeb pede cadastro |
| Copasa no COMUSA | Vazão das ETEs Arrudas e Onça, ampliação da Onça, monitoramento dos rios que recebem o esgoto | Atas e apresentações em PDF na página do Conselho Municipal de Saneamento, no site da Prefeitura | Leitura manual. Os números variam entre documentos (ver abaixo) |
| Trata Brasil, Ranking do Saneamento | Posição das 100 maiores cidades | PDF anual | Serve de referência, não de dado: as reportagens põem BH em 52º ou 53º em 2026 |
| Arsae-MG | Painel de indicadores por município | Site | O certificado do site falhou na verificação; não contornei |
| INMET | Chuva | Já ligado no radar (`connectors/inmet.py`) | Funciona |

## As ideias

Cada uma passa pelo checklist do briefing: que fluxo mostra, quem paga e quem ganha, com que evidência compara.

### 1. Placar das bacias (o mais barato e o mais forte)

**No ar desde 26/12/2026**, junto com os rios escondidos (ideia 2, primeira camada): dois mapas em SVG nos cartões do painel de Saneamento e clima, na gaveta Números. Os desenhos saem de `pipeline/bacias.py` ([ADR 0019](../decisoes/0019-mapas-da-agua-em-svg.md)).


Um mapa de BH dividido nas 98 bacias, pintado pelo ISA. Clicar numa bacia mostra o que pesa: água, coleta de esgoto, interceptação, lixo e gente em área de inundação. Ao lado, a lista das bacias da pior para a melhor.

- **Fluxo:** o esgoto que sai das casas e não chega à estação. É o que explica o Arrudas e o Onça sujos mesmo com duas ETEs grandes.
- **Quem paga e quem ganha:** quem mora na bacia ruim paga com o córrego aberto e a enchente. A conta da interceptação é da Copasa e da Prefeitura.
- **Evidência:** compara bairro com bairro dentro da própria cidade, com o índice da própria Prefeitura.
- **Como:** um conector de WFS no pipeline baixa a camada uma vez por mês, simplifica os polígonos e grava um GeoJSON pequeno. O site desenha o mapa em SVG na hora do build, sem biblioteca de mapa. Fica leve e combina com o mapa estilizado da Cultura.

### 2. O mapa da água

**No ar desde 29/12/2026**, em cartões separados no mesmo painel: as estações, as áreas de risco de inundação e as nascentes, além dos rios escondidos. A lista das estações está em [estacoes_agua.yaml](../estacoes_agua.yaml). Desde 30/12/2026, um sexto mapa acende os rios citados nas notícias dos últimos 30 dias (`pipeline/rios.py`).

A mesma base de bacias, com camadas que se ligam e desligam:

- **Os rios escondidos:** cada trecho com a cor do tipo de canal. Mostra de uma vez que um terço dos rios virou avenida. É o pano de fundo do Parque Linear Arrudas e do Drenurbs.
- **As estações:** as ETEs Arrudas e Onça, as estações de tratamento de água (Bela Fama, no Rio das Velhas, e as do Sistema Paraopeba) e os reservatórios. Como a camada do estado não tem nome, a lista vira um arquivo à mão, `docs/estacoes_agua.yaml`, nos moldes do `casos.yaml`: nome, operador, coordenadas, capacidade e a fonte de cada número.
- **Inundação e nascentes:** as 362 manchas de risco e as 1.525 nascentes.
- **As notícias no mapa:** um item que cita "Arrudas" ou "Onça" acende o rio. Os nomes dos córregos da camada servem de dicionário. **Feito em 30/12/2026**, com os 127 rios que têm nome e a Lagoa da Pampulha: o nome só vale depois de "córrego", "ribeirão" ou "rio", e isso tirou o ruído. São poucas notícias: 8 em dezembro (de 3 a 30), em 3 rios.

### 3. O caminho da água

**No ar desde 30/12/2026** (`CaminhoDaAgua.astro`), com os volumes de BH no Sinisa 2025, em litros por segundo: 8.509 saem das estações, 3.164 se perdem, 473 têm outros usos, 4.872 são consumidos, 3.966 viram esgoto coletado e 3.741 são tratados. Três cuidados: a "água importada" fica de fora (a Copasa diz ter errado o campo); o volume de esgoto pode ser estimado em 80% do consumo, como o glossário permite; e a divisão de 70% e 30% entre os rios é de 2022.

A ideia original: um diagrama, não um mapa: a água sai do Rio das Velhas e do Paraopeba, passa pelas ETAs, chega às casas (e se perde no caminho), vira esgoto, vai ou não para a ETE e volta ao Rio das Velhas. Cada seta leva o número do ano e a fonte: atendimento de água, perdas, esgoto coletado e esgoto tratado, do SINISA. É o "rio dos três fluxos" do épico, desenhado de verdade com água.

### 4. Monitor de índices

Uma gaveta **Dados** dentro de Saneamento e clima, como a da Política:

| Indicador | Fonte | Frequência |
|---|---|---|
| População com água, com coleta e com tratamento de esgoto | SINISA | Anual |
| Perdas de água (BH e RMBH) | SINISA; a Copasa divulga a RMBH (37,6% em junho de 2025) | Anual ou semestral |
| Investimento por habitante | SINISA | Anual |
| Volume dos reservatórios do Paraopeba | ANA SAR | Diário ou semanal |
| IQA do Arrudas, do Onça e do Rio das Velhas | Igam | Trimestral ou mensal |
| Chuva do mês contra a média | INMET (já ligado) | Diário |
| Licença das ETEs | IDE-Sisema | Semestral |

Os anuais entram como cartão com a data e a fonte. Os frequentes, com uma linha do tempo curta.

### 5. Comparações (benchmarks)

- **Contra a meta:** barras de progresso até a meta do Marco Legal para 2033 (99% com água, 90% com esgoto) e até a meta de perdas de 25% que a própria Copasa assumiu.
- **Contra as capitais:** BH ao lado das outras 26 capitais, com os dados do SINISA. É melhor que repetir o ranking do Trata Brasil, que tem metodologia própria e posições que as reportagens nem sempre repetem igual. O ranking entra como referência.
- **Contra outras cidades que resolveram:** candidatos ao [repertório de casos](../casos.yaml), a conferir: o Drenurbs da própria BH, Seul (Cheonggyecheon), Madri (Madrid Río) e as metas antecipadas de São Paulo, que o briefing já cita.

### 6. Quem decide, na agenda

As reuniões do COMUSA e as plenárias do CBH Rio das Velhas (já ligado) entram na agenda de Política. As atas do COMUSA são PDFs: entram como link, sem resumo automático por enquanto.

## Por onde começar

1. **Placar das bacias e rios escondidos**, num PR só: um conector de WFS, dois GeoJSON e um mapa SVG. Uma base, uma fonte, nenhum cadastro.
2. ~~**Monitor do SINISA**~~ com as metas de 2033 e a comparação entre capitais: no painel desde 30/12/2026.
3. ~~**O diagrama do caminho da água**~~: no painel desde 30/12/2026.
4. ~~**ANA SAR**~~: no painel desde 30/12/2026. **Igam**: as séries estão no repositório do instituto (planilhas de 1997 a 2025).

## Cuidados

- **Datas:** a camada do ISA no BHMap não traz data, e era a de 2020. Os números vêm do texto do Plano (`docs/isa_bacias_2024.csv`).
- **Os números da Copasa variam.** Vale a ata 158 do COMUSA (janeiro de 2024), onde a própria Copasa informa: ETE Arrudas com média de 2.500 l/s e capacidade de 3.375 l/s; ETE Onça com média de 2.147 l/s. O governo do Estado fala em 1.800 l/s na Onça, que iria a 2.700 l/s com a ampliação. O TCE suspendeu essa licitação em abril de 2026, e até 29/12/2026 não achei decisão final. Cada número entra com a data e o documento.
- **Licença vencida?** Na camada do estado, uma ETE de BH aparece com "licença válida até 24/07/2026". A camada foi revisada em 2023: antes de virar notícia, é preciso conferir a situação atual.
- **Nada de contornar:** a Arsae falhou na verificação do certificado e ficou de fora. A API nova do HidroWeb pede cadastro, e criar conta é com o dono.
- **A nuvem:** testei do computador local. O GitHub Actions pode ser recusado, como já aconteceu com outras fontes.
- **LGPD:** são dados de território e de órgãos públicos; nenhuma pessoa aparece.

## Para o dono decidir

1. ~~**Onde mora**~~ e ~~**o mapa**~~: em 26/12/2026, ao mandar seguir, ficou o mais simples. Os mapas estão nos cartões do painel dos épicos (gaveta Números, aba Saneamento e clima) e são SVG estático. Se a ficha do épico (B5) sair, eles mudam de lugar sem refazer nada. Uma biblioteca com zoom e ruas fica para quando houver pontos para clicar (as estações, as notícias)
2. **ANA:** vale criar o cadastro no HidroWeb para ter nível e vazão do Arrudas quase em tempo real?

## Fontes

- [BHMap e IDE-BHGEO, acesso aos dados](https://prefeitura.pbh.gov.br/bhgeo/acesso-aos-dados); [curso d'água no portal de dados abertos](https://ckan.pbh.gov.br/pt_BR/dataset/curso-d-agua/resource/da15782b-7aa7-4d6c-b687-809960448e5a)
- [Plano Municipal de Saneamento 2024–2027, mapas](https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/obras-e-infraestrutura/volumeii_mapas-pms2024_2027.pdf)
- [IDE-Sisema, Estações de tratamento de esgoto](https://idesisema.meioambiente.mg.gov.br/geonetwork/srv/api/records/1e0805ef-2326-4d3a-8f48-9e7562e53f61)
- [SINISA, planilhas de informações e indicadores](https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/saneamento/sinisa/planilhas-de-informacoes-e-indicadores)
- [Igam, monitoramento da qualidade das águas](https://igam.mg.gov.br/monitoramento-da-qualidade-das-%C3%A1guas); [dados primários](https://www.mg.gov.br/servico/acessar-dados-primarios-de-qualidade-das-aguas)
- [ANA, SAR](https://www.ana.gov.br/sar/); [webservice de telemetria](https://telemetriaws1.ana.gov.br/ServiceANA.asmx)
- COMUSA: [ata 158 (jan/2024), ETE Arrudas](https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/obras-e-infraestrutura/2026/ata-no-158-30_01_24.pdf); [ata 140 (jul/2021), ETE Onça](https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/obras-e-infraestrutura/ata-no-140-27_07_21.pdf); [Copasa, monitoramento de corpos receptores (jun/2025)](https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/obras-e-infraestrutura/2025-junho_copasa_monitoramcorposreceptores.pdf)
- [Agência Minas, perdas na RMBH e plano de R$ 3,7 bilhões](https://www.agenciaminas.mg.gov.br/noticia/copasa-anuncia-r-3-7-bilhoes-para-reduzir-perdas-de-agua-na-regiao-metropolitana-de-belo-horizonte/)
- [Trata Brasil, Ranking do Saneamento 2026](https://tratabrasil.org.br/ranking-do-saneamento-2026/); [O Fator sobre BH no ranking](https://ofator.com.br/informacao/mg-tem-duas-cidades-no-top-20-de-ranking-sobre-saneamento-mas-bh-registra-a-pior-taxa-de-perdas-de-agua-entre-as-capitais/)
