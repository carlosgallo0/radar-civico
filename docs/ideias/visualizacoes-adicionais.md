# Visualizações adicionais dos épicos

Desenhos que contam o que um número só não conta: no espaço, no tempo ou com clique que filtra. Levantados em 30/12/2026, com as fontes testadas no mesmo dia, e postos em fila pelo dono. Os que já foram ao ar ficam em "Para ver melhor", no painel de números e na ficha de cada épico (`site/src/components/quadros`, `site/src/lib/quadros.ts`).

**Tamanho:** 🟢 pequeno · 🟡 médio · 🔴 grande.

## Início da fila

| | Visualização | Épico | Situação |
|---|---|---|---|
| ✅ | **Três contagens da violência** | Direito à cidade | No ar em 30/12/2026 |
| ✅ | **Calendário do calor** | Saneamento e clima | No ar em 30/12/2026. O robô atualiza todo mês |
| ✅ | **Sua parte da dívida** | Orçamento e gestão | No ar em 30/12/2026. Faltam os juros por morador e a série no tempo (E19) |
| ✅ | **Relógio da cesta básica** | Orçamento e gestão | No ar em 30/12/2026. O preço é conferido à mão |
| ✅ | **Nascer em BH** | Redes humanas | No ar em 30/12/2026. É a primeira peça do "Meu território" |
| ✅ | **Meu território** | Todos | No ar em 30/12/2026, em `/meu-territorio/`, no painel e nas fichas |
| 🟡 | **Escolas que surpreendem** | Redes humanas | Falta achar a renda dos alunos por escola |
| 🟡 | **Um dia de BH, de ônibus** | Direito à cidade | Dado aberto e mensal |
| 🟡 | **Quantos empregos cabem em uma hora** | Direito à cidade | Dado aberto, de 2019 |
| 🟡 | **Prometido × entregue** | Orçamento e gestão | Dado aberto, a cada quatro meses |
| 🟢 | **Porta giratória do emprego** | IA e trabalho | Espera o arquivo do Caged, que o dono baixa |

## Meio da fila

Nenhuma é pequena.

| | Visualização | Épico | O que falta saber |
|---|---|---|---|
| 🟡 | **Onde a sua renda compra** | Direito à cidade | A regra de financiamento a usar na conta |
| 🟡 | **A cidade que envelhece** | Redes humanas | Se o Censo separa, por bairro, quem mora só |
| 🟡 | **Calor × árvore × renda** | Saneamento e clima | A renda por bairro no Censo 2022 |

## Final da fila

| | Visualização | Épico |
|---|---|---|
| 🔴 | **Mapa das profissões** (a primeira deste grupo) | IA e trabalho |
| 🟢 | **A cidade que muda de lugar** | Direito à cidade |
| 🟡 | **Onde as empresas nascem** | IA e trabalho |
| 🔴 | **O rio do dinheiro** | Orçamento e gestão |

O levantamento dos dados da Prefeitura, com o passo a passo técnico, está em [dados da Prefeitura](../epicos/dados-da-prefeitura.md).

O **Mapa da cultura** está sendo feito na faixa de Cultura e não entra nesta fila.

## O que se sabe de cada uma

**Meu território.** Um mapa dos 40 territórios que filtra todos os épicos. A Prefeitura publica 49 indicadores para cada um (bebês, escolas, dengue, moradia, pobreza, homicídio de jovens, esgoto), em geral ano a ano: [indicadores ODS](https://ckan.pbh.gov.br/dataset/indicadores-dos-objetivos-de-desenvolvimento-sustentavel-ods). `pipeline/territorios.py` já traz o desenho, os bairros e a série; um indicador novo é um código a mais em `INDICADORES`. O território escolhido já vai para a URL (`?territorio=L4`).

**Escolas que surpreendem.** Cada escola é um ponto: renda dos alunos de um lado, nota do outro. As que ficam acima do esperado viram pauta de solução. Pedido do dono: pública e particular juntas. O Ideb 2025 por escola [está aberto](https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb/resultados/2005-2025), mas por escola ele costuma cobrir só a rede pública; para as particulares, a candidata é a nota do Enem. Conferir as duas coisas. Nunca publicar a lista sem a renda ao lado.

**Um dia de BH, de ônibus.** Hexágonos que enchem e esvaziam com a hora; clicar mostra para onde as pessoas dali vão. [Matriz da bilhetagem](https://ckan.pbh.gov.br/dataset/matriz-origem-destino), todo mês, com a hora da origem. Quase 700 mil viagens por dia útil em setembro de 2025; 31% terminam no Centro-Sul ou no Hipercentro. Não vê carro, moto nem quem vai a pé. O arquivo tem um código por cartão: publicar só somas, e esconder os lugares com pouca gente (LGPD).

**Quantos empregos cabem em uma hora.** Clicar onde se mora acende o que dá para alcançar. [Ipea, 2019](https://www.ipea.gov.br/acessooportunidades/dados/). O arquivo do país tem 450 MB: uma carga só, guardando BH.

**Prometido × entregue.** Um quadradinho por meta do [plano plurianual](https://ckan.pbh.gov.br/dataset/ppag-monitoramento), com a justificativa oficial no clique. De 1.096 metas comparáveis, 333 estavam em zero até agosto de 2026, mas parte pode ter prazo só em dezembro. O BHMap tem 1.631 obras, 56 paralisadas.

**Porta giratória do emprego.** Duas correntes por setor, quem entra e quem sai, mês a mês. O Caged por cidade só existe no Google Drive, que fecha a porta ao robô, e por FTP, que não passa pelo `connectors/http.py`. O caminho é o dono baixar a tabela pela issue do mês. Só publicar se o desenho ficar bom.

**Onde a sua renda compra.** Arrastar a renda acende os bairros. [ITBI](https://ckan.pbh.gov.br/dataset/itbi-relatorios) mês a mês: em novembro de 2026, o m² mediano de apartamento foi de R$ 3,4 mil no Paulo VI a R$ 10,9 mil na Savassi. Só medianas por bairro, nunca o endereço.

**A cidade que envelhece.** Pirâmide de idade por bairro. O IBGE publica os [agregados por bairro](https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/Agregados_por_Setores_Censitarios/), com 476 bairros de BH.

**Calor × árvore × renda.** O BHMap tem o risco de onda de calor em 3.046 hexágonos (`ONDAS_CALOR_AREA_PRIORITARIA_SBN`).

**Mapa das profissões.** Bolhas por ocupação: exposição à IA, salário, vagas e parcela de mulheres. Cruza a RAIS com o método da OIT; nenhuma das duas foi testada.

**A cidade que muda de lugar.** De 2010 a 2022, 328 de 467 bairros perderam moradores, e BH ganhou 121 mil casas (BHMap, `POP_DOMIC_BAIRRO_2010` e `_2022`). Há também a mancha urbana de 1918 a 2018.

**Onde as empresas nascem.** BHMap, `ATIVIDADE_ECONOMICA`, 582 mil registros. Traz nome e até CPF de MEI: só somas por área. Pode não incluir as que fecharam.

**O rio do dinheiro.** De onde vem, para que área vai, quem recebe. [Despesas da Prefeitura](https://ckan.pbh.gov.br/dataset/despesas-orcamentarias): 288 mil linhas de 2026, com empresa e valor, atualizadas em 30/12/2026.
