# Dados abertos da Prefeitura: o que há e onde encaixa

Levantamento de 30/12/2026, feito com o robô do projeto. Cruza o portal de dados abertos da Prefeitura e o arquivo de indicadores dos ODS com os [indicadores por épico](indicadores.md) e o [backlog](../backlog.md).

## O que há

| Fonte | O que é | Atualização |
| --- | --- | --- |
| [Indicadores ODS](https://dados.pbh.gov.br/dataset/indicadores-dos-objetivos-de-desenvolvimento-sustentavel-ods) | 171 indicadores num arquivo só: **49 por território**, 85 por regional, vários por sexo, raça e idade. O mais antigo começa em 2000 | Anual; o de 2026 saiu em 21/12 |
| [Portal de dados abertos](https://dados.pbh.gov.br) | 614 conjuntos, com API. Parte está parada ou repetida | De diária a abandonada |
| [BHMap](https://bhmap.pbh.gov.br) | 354 camadas de mapa. Já é a fonte dos mapas da água | Varia por camada |

**Território** é a divisão de planejamento da Prefeitura: 40, mais o Hipercentro, com nomes como L4 e CS1. Na tela, o nome precisa virar bairro ("Alto Vera Cruz, Taquaril e vizinhos"); a camada `SETOR_CENSITARIO_2022` do BHMap liga cada setor ao bairro e ao território, e `TERRITORIO_GESTAO_COMPART` traz o contorno.

Os 49 por território, por épico: Direito à cidade 16, Saneamento e clima 8, Redes humanas 25. **IA e trabalho e Orçamento e gestão não têm nenhum**; no Meu território, entram a renda do Censo 2022 (IBGE, somada por setor) e as obras do BHMap.

## Indicadores que já temos e melhoram

| Épico | Indicador | Hoje | Com os dados da Prefeitura |
| --- | --- | --- | --- |
| 1 | Pessoas em situação de rua | 16.115, não confirmado, à mão | **Confirmado** (maio de 2026) e já em **16.639** em agosto. Mensal, por regional: Centro-Sul 5.374, Noroeste 4.128. Inclui cadastros de até 4 anos; só com os dos últimos 2 anos, eram 12.758 no fim de 2025 |
| 1 | Assassinatos | Só a cidade | Homicídio de homens de 15 a 29 anos por território, 2010 a 2024: BH 44 por 100 mil; CS5 (Barragem Santa Lúcia e vizinhos) 184,9 |
| 1 | Violência contra a mulher | Seis meses, à mão | Série de 2013 a 2025 da cidade e feminicídios (18 mortes e 31 tentativas em 2025) |
| 2 | Esgoto | Cidade e bacia | Também por território: de 74,2% (NE3) a 99,7% (O1), em 2024 |
| 2 | Água perdida | 78,17% ou 37,18% | A Prefeitura usa 38,13% para 2025, com série desde 2001. Reforça o segundo número |
| 2 | Lixo reciclado | "Cerca de 1%", conta nossa | 1,11% em 2025, oficial, com série |
| 2 | Gente em área de risco | 3,6 mil, da imprensa | Parte das construções de vilas em risco alto ou muito alto, por território (2023) |
| 3 | Trabalho informal | 35,4%, Minas | **28,2%, BH**, em 2025, por sexo e raça. Conta diferente da do IBGE: não emendar |
| 3 | Desemprego de jovens | 8,6% num trimestre, instável | Média anual desde 2012: 12,3% em 2025, contra 30% em 2020 |
| 5 | Mortes de bebês | 10,7 (2024) | 11,0 em 2025, preliminar, e a série por território desde 2002 |
| 5 | Mortes antes da hora | 209 (2024), de PDF | Série desde 2000; 198,8 em 2025, preliminar |
| 5 | Nota das escolas | 6,2 e 5,2, da imprensa | Os mesmos valores em fonte oficial, e por território até 2023 |
| 5 | Espera por especialista | 59,9%, de PDF | Série desde 2013: 57,6% em 2025. A diferença para os 59,9% não está explicada: conferir antes de trocar |

## O que era difícil e ficou mais fácil

| Pedido ou lacuna | Antes | Agora |
| --- | --- | --- |
| Mapa de calor de onde se mora e onde se trabalha | Só a pesquisa de 2012 | Matriz de origem e destino dos cartões de ônibus, por hexágono e hora, todo mês. No ar em `/dia-de-onibus/`. Aproxima; não mede casa e trabalho, nem quem vai de carro, moto ou a pé |
| Obras em andamento | 598, só as concluídas | 1.631 empreendimentos no BHMap (`EMPREENDIMENTOS_SUDECAP`), com situação: 60 em obra, 56 paralisados, 206 cancelados. **Seguem faltando valor e prazo** |
| Prometido contra entregue | Planilha à mão | Metas do plano plurianual a cada 4 meses, com o previsto, o feito e a justificativa |
| Cultura perto de casa | Pesquisa única de 2024 | 26,6% das casas têm equipamento cultural público ou gratuito a 10 minutos a pé, por território: de zero a 98,5% |
| Mapa da cultura | Faltavam as coordenadas | 57 equipamentos públicos e 8.762 eventos autorizados com localização. As casas privadas continuam faltando |
| Mercado imobiliário e bairros | Outro projeto | ITBI por mês, até novembro de 2026; população e casas por bairro em 2010 e 2022 |
| Qual o problema de cada região | Sem fonte | Ouvidoria: 45 mil manifestações de janeiro a novembro de 2026, com serviço e, em parte, regional. **No ar desde 31/12/2026**, em Do que BH mais reclama |

## O que continua sem resposta

- **Empresas que fecham.** O cadastro tem data de abertura, mas parece não retirar quem fechou: numa amostra de 32 mil registros, nenhum sumiu em um ano.
- **Quanto o aluguel pesa na renda.** O arquivo aberto do CadÚnico não traz o aluguel. O déficit habitacional dos ODS parou em 2014.
- **Solidão, efeito da IA, quem adoece de calor, crimes por bairro, tempo de viagem por região.** Nada no portal.

## Cuidados

- **Território pequeno balança.** Em 2025, a morte de bebês foi de zero a 21,6 por mil. O CS5, com 15 mil moradores, chega a uma taxa altíssima de homicídio de jovens com poucos casos. Mostrar a média de alguns anos.
- **2025 é preliminar** na saúde. A taxa de suicídio do ano (1,2, contra 6,1 em 2024) está claramente incompleta: não publicar.
- **Não usar por território ou regional:** acesso à creche (população de 2010; chega a 119%), coleta seletiva (chega a 131%) e violência contra a mulher do Sinan (as regionais não fecham com a cidade).
- **Pobreza do CadÚnico** parece ser parte dos inscritos, não dos moradores: Lourdes e Savassi aparecem com a maior taxa. Confirmar antes de usar.
- **Leitura no 2º ano:** 78,2% aqui (Proalfa) e 68,58% no painel (MEC) são provas diferentes.
- **A velocidade de caminhada mudou em 2023** nos indicadores de 10 minutos: não comparar com os anos anteriores.
- **LGPD.** Vários arquivos têm uma linha por pessoa (CadÚnico, rua, cartões de ônibus, estudantes) ou nome e CPF (cadastro de empresas, folha). Só somar e descartar; esconder grupos pequenos.
- **O portal cai.** Ficou fora do ar em 14/12/2026. Guardar o último valor com a data.
