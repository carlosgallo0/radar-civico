# 0021. A região de cada rolê

**Data:** 30/12/2026

## Contexto

Barreiro, Venda Nova, Norte e Nordeste têm 45% dos moradores de BH e apareciam em 6% dos eventos da agenda ([análise](../fontes_ideias.md)). O dono quer saber a região de cada rolê, para medir as lacunas e, mais adiante, filtrar e desenhar o mapa.

## Decisão

- **Dez regiões:** as 9 regionais da Prefeitura e o Hipercentro, que ela desenha à parte e nós também, porque sozinho ele tem mais eventos que quase todas. Quem quiser a conta oficial das 9 soma o Hipercentro à Centro-Sul. O que é fora de BH vai para `entorno`, com o município.
- **De onde sai**, nesta ordem: o ponto no mapa, quando a fonte dá; a casa, de `docs/casas_regiao.yaml`, à mão; e o bairro do endereço, de `pipeline/regioes.json`, que `pipeline/regioes.py` monta com as camadas abertas do BHMap. Quando nada disso resolve, a região fica vazia: melhor não saber que chutar.
- **Bairro dividido** entre duas regiões (19 dos 493) fica com a que tem a maior parte. As casas nesses bairros entram na lista à mão.
- **Onde fica:** na tabela `item_territorio`, que existia desde o começo e estava vazia, refeita ao fim de cada coleta para todos os eventos; e no `radar.json`, em `regioes` (lista, porque um festival passa por várias), `bairro` e `municipio` de cada evento. A lista das regiões, com nome e moradores, vai em `regioes`, na raiz.
- `python -m pipeline.cobertura` mostra os rolês por região.

## Consequências

- Sem migração. O filtro no site é outro passo, e só precisa ler `evento.regioes`.
- Casa nova sem bairro no endereço fica sem região até entrar no `casas_regiao.yaml`; corrigir o arquivo corrige também os eventos antigos.
- O endereço não é procurado no mapa: dois lados de uma avenida que divide regiões podem cair na região errada.
