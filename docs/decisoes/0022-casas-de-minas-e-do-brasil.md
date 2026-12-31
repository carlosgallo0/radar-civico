# 0022. Assembleia, Câmara dos Deputados e Senado no formato da Câmara de BH

Data: 30/12/2026

## Contexto

O plenário, as fichas e as comissões foram feitos para a Câmara de BH (ADR 0007, 0020 e 0021), e o dossiê do módulo pede os mesmos componentes para as outras casas (`docs/modulo_camara_votos.md`, seção 1). As três têm API aberta com a composição e as comissões.

## Decisão

- Um conector por casa, cada um com um registro só, a lista inteira de hoje: `almg_composicao`, `camara_composicao` e `senado_composicao`. A cada 3 dias, como os vereadores: a composição muda pouco, e o banco descarta o que não mudou.
- O formato é um só (`connectors/parlamento.py`): quem está em exercício (id da casa, nome parlamentar, partido, UF, gênero, foto oficial, página, titular ou suplente, desde quando, bloco, lideranças) e as comissões (tipo, página, membros com cargo e suplência). Segue o dos vereadores, para o site desenhar as quatro casas com os mesmos componentes.
- O que cada API dá, em 30/12/2026:

| | Assembleia | Câmara dos Deputados | Senado |
|---|---|---|---|
| Em exercício | 77 | 513 | 81 |
| Gênero | pelo histórico das comissões; a ficha só de quem não está em nenhuma | pela busca por sexo | na lista |
| Titular ou suplente, desde quando | só na ficha | não | na lista |
| Bloco | não | não (os blocos são de partidos, sem a lista deles) | na lista |
| Comissões | 23 permanentes e 4 extraordinárias | 30 permanentes | 16 permanentes (as CPIs ainda sem membros saem) |
| Acessos por rodada | uns 30 (72 s) | uns 65 (80 s) | uns 20 (45 s) |

- A Assembleia não pede a ficha de todos: as 77 levavam a rodada a 219 s, perto dos 6 minutos de cada fonte na coleta, e a Assembleia às vezes demora a responder fora do Brasil.
- Lideranças ficam para depois: a Câmara as publica numa lista de 3 mil cargos com o histórico inteiro, e as outras duas não as têm na API.
- Telefone, e-mail, endereço e data de nascimento, que as fichas trazem, não são guardados (princípio 7).
- Em 1º/2/2027 começa a legislatura nova nas três casas. Os conectores leem sempre quem está em exercício hoje, então a troca entra sozinha na rodada seguinte.

## No site

- A exportação (`pipeline/parlamentos.py`) põe as três casas em `radar.json → parlamentos`, com a sigla do site, as comissões de cada um e os projetos que cada um assina entre os que o Radar leu (uma amostra, e o site diz isso). Na comissão, o partido é o da lista de quem está em exercício: a Câmara corta a sigla em oito letras ali ("REPUBLIC").
- Componentes genéricos, que recebem a casa: `PlenarioDaCasa` (o mesmo hemiciclo de BH, com maioria e três quintos, por bloco quando a casa publica), `Bancada` (plenário e fichas lado a lado, em esquerda, centro e direita), `ComissoesDaCasa` e `PistaDaBancada`.
- Em 31/12/2026 a Câmara de BH passou para os mesmos componentes, e os dela (`PlenarioCamara`, `Vereadores`, `Comissoes`, `CartaoVereador`, `lib/camara.ts`) saíram. O pipeline segue exportando os vereadores, as comissões e a composição de BH como antes; `site/src/lib/cmbh.ts` os junta num `Parlamento` com id `cmbh`. Assim o contrato do `radar.json` não muda, e o adaptador é testado sem o arquivo (`site/tests/cmbh.test.mjs`).
- O que só BH tem entra no formato como opcional, e cada componente usa quando há: votos de 2024 (tamanho da bolinha, coluna da tabela, ordem no partido), partido da eleição, "desde" pela origem, requerimentos, leis e relatorias, o que assinou por último, dois terços no lugar de três quintos, e das comissões os épicos, a reunião fixa, as pautas, as reuniões e o que trata cada uma. As comissões das quatro casas ganharam os três níveis de BH (bloco, comissão aberta com a lista das outras ao lado, estado na URL); fora de BH, por enquanto, sem pautas.
- Na pista, BH tem a forma `bolinhas` (cada vereador e cada comissão, que crescem até o plenário e os blocos ao abrir); as outras casas, maiores, a `barra`.
- Os ids dos vereadores passaram a ter o prefixo da casa (`cmbh-arruda`), como nas outras. Os filtros de BH na URL seguem curtos (`?partido=`, `?bloco=`, `?vereador=`, `?comissao=`); os das outras levam a casa (`?partido-senado=`).
- Gavetas: em Minas, Deputados estaduais e Comissões; no Brasil, Deputados federais, Senadores e Comissões (as duas casas).
- Na Câmara dos Deputados, as fichas são só da bancada de Minas (53); o plenário mostra os 513, e a legenda tem a caixa "Minas Gerais", que acende a bancada.
- As fotos dos 671 entram aos poucos: o cache das fotos passa de uma montagem para a outra, e cada montagem baixa por até 5 minutos. Até lá, as iniciais.
