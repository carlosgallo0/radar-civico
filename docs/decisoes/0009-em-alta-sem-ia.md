# 0009 — Em alta, sem IA

**Decisão (12/12/2026).** Os assuntos em alta saem de uma contagem de palavras feita na exportação (`pipeline/em_alta.py`), sem IA e sem custo. Na página, viram uma linha: o assunto mais citado à esquerda, maior e mais escuro, e os outros diminuindo e clareando até sumir. Embaixo de cada um, em quantas notícias aparece e um mapa de calor com um quadradinho por pedaço da janela.

**Como conta.**

- Título e linha fina, que é tudo o que o radar guarda dos veículos. Uma notícia conta uma vez, por mais que repita a palavra; o assunto precisa estar em ao menos um título, porque a linha fina sozinha traz muito ruído. Quem lê pode trocar para "só título".
- Palavras soltas, pares vizinhos ("ajuste fiscal") e trios ligados por "de" ("greve de ônibus"). Plural conta com o singular.
- Duas listas no começo do arquivo: palavras vazias (nunca contam) e genéricas (só contam dentro de uma expressão, como "governo" em "governo federal"). Verbos e particípios no plural também são genéricos. As listas se ajustam à mão.
- Uma palavra some atrás da expressão que cobre a maior parte das notícias dela ("greve" atrás de "greve de ônibus"); um nome some atrás de outro que já diz o mesmo ("Lula da Silva" atrás de "Lula").
- Janelas de 24 horas, 7 dias e 60 dias, por instância, comparadas com a janela anterior do mesmo tamanho. A seta de crescimento só aparece quando há notícias guardadas da janela anterior inteira.
- Crimes, acidentes e famosos ficam de fora: o nome de quem não é figura pública não pode virar assunto (LGPD).

**Por quê.** A nuvem de palavras clássica é bonita de longe e difícil de ler: o tamanho sozinho não diz a ordem nem o número. A linha guarda a ordem, mostra o número e ocupa uma faixa só.

**Limites.** Sem saber gramática, a contagem às vezes pega uma palavra genérica; a correção é pôr a palavra numa das listas. A IA pode entrar depois só para dar nome ao assunto, uma vez por dia.
