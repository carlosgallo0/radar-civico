# 0017 — New York Times: só as principais, por 48 horas

**Data:** 20/12/2026

**Problema.** O Mundo precisava de imprensa internacional de referência, sem poluir: os veículos publicam dezenas de notícias por dia, e quase todos proíbem robôs.

**Decisão.** Ligar só o New York Times, pelo RSS oficial (Mundo e capa). É o único dos nove avaliados que autoriza por escrito mostrar títulos e links num site não comercial ([página do RSS](https://www.nytimes.com/rss), [termos do RSS](https://static01.nyt.com/services/xml/rss/termsconditions.html)). O levantamento dos outros oito está em [ideias de fontes](../fontes_ideias.md#imprensa-internacional-20122026).

**Como escolhe as principais** (`pipeline/principais.py`, sem IA):

- Só as seções de notícia; vídeo, boletim, obituário de artista e notícia local do Canadá ficam de fora, salvo, no caso do Canadá, o que estiver na capa.
- Na frente, o que esteve na capa do jornal e o assunto que outra fonte do Radar também deu (dois nomes em comum: pessoas, lugares ou organizações, das etiquetas do próprio jornal). Depois, o mais recente.
- Uma por assunto, no máximo duas por região e oito por dia.

**O que os termos pedem, e como fica:**

| Termo | No Radar |
|---|---|
| Crédito e link visível para os termos | Cartão próprio no Mundo, com os dois |
| Texto sem mudança nem tradução | Título e linha fina inteiros, em inglês |
| Sem arquivo | Some do site e do banco 48 horas depois de publicada. Sai do banco antes do backup, e a próxima coleta traz de volta o que ainda está no prazo. O artefato da montagem do site dura 2 dias |
| Sem mineração de dados nem IA | Fora do Em alta, da junção de repetidas e dos épicos. **Nunca mandar para a IA**, nem na edição semanal |
| Uso não comercial | Rever se o site passar a ter receita. O cafezinho por Pix, hoje sem chave, pode gerar dúvida |

**Riscos aceitos.** Os termos pedem o feed "na forma recebida"; mostrar só uma parte dele é interpretação nossa. Comparar nomes para achar a coincidência também é uma leitura automática, que não fica guardada além das 48 horas. Se o jornal pedir, basta trocar `ativo` para `false`: a coleta seguinte apaga o que venceu.

**Limite.** Um veículo só não dá equilíbrio editorial. O próximo candidato é o The Guardian, pela API.
