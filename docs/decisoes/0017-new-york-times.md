# 0017 — New York Times: uma fonte como as outras, dentro dos termos do RSS

**Data:** 20/12/2026. Revista no mesmo dia, a pedido do dono: a primeira versão trazia até 8 notícias por dia, por 48 horas, num cartão próprio em Política.

**Problema.** O Mundo precisava de imprensa internacional de referência, e quase todos os veículos proíbem robôs.

**Decisão.** Ligar só o New York Times, pelo RSS oficial (Mundo e capa). É o único dos nove avaliados que autoriza por escrito mostrar títulos e links num site não comercial ([página do RSS](https://www.nytimes.com/rss), [termos do RSS](https://static01.nyt.com/services/xml/rss/termsconditions.html)). O levantamento dos outros oito está em [ideias de fontes](../fontes_ideias.md#imprensa-internacional-20122026).

**Como entra no feed** (`pipeline/etiquetas.py`, sem IA):

- Entra tudo o que é notícia nos dois feeds, sem teto. Ficam de fora vídeo, boletim e opinião.
- O jornal marca cada notícia com a seção e com etiquetas de assunto, lugar e pessoa. Por elas, e não pelo texto, se decide o eixo (Política; Economia, espaço e vida; Cultura), o tema e os épicos. A primeira etiqueta que diz um assunto vale; as três primeiras dão peso 1 ao épico, as outras, 0,5.
- Crime e acidente ficam recolhidos, como nas outras fontes.
- Nos cartões de assunto, entra a notícia que tem a etiqueta do lugar, da pessoa ou da organização do cartão ("Ukraine" em "Ucrânia").

**O que os termos pedem, e como fica:**

| Termo | No Radar |
|---|---|
| Crédito e link visível para os termos | No pé da gaveta de notícias do Mundo; o nome do jornal, em cada notícia |
| Texto sem mudança nem tradução | Título e linha fina inteiros, em inglês |
| Não oferecer arquivo a terceiros, nem do que já saiu do site | Fica 30 dias no site e no banco. O prazo é escolha nossa: os termos não dão número. Sai do banco enquanto o backup, que é público, é feito, e volta em seguida (`pipeline/efemeras.py`). O artefato da montagem do site dura 2 dias |
| Sem mineração de dados (robots.txt do jornal) nem treino de IA | O texto fica fora da contagem do Em alta e da junção de repetidas. **Nunca mandar para a IA**, nem na edição semanal |
| Uso não comercial | Rever se o site passar a ter receita. O cafezinho por Pix, hoje sem chave, pode gerar dúvida |

**Riscos aceitos.** Os termos pedem o feed "na forma recebida"; mostrar só as notícias dele, em faixas e cartões nossos, é interpretação nossa. Usar as etiquetas do jornal para arrumar as notícias também é. Se o jornal pedir, basta trocar `ativo` para `false`: a notícia some do site na montagem seguinte.

**Limite.** Um veículo só não dá equilíbrio editorial. O próximo candidato é o The Guardian, pela API.
