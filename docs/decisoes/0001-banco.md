# 0001 — Banco: esquema próprio e usuário restrito

**Data:** 10/12/2026

- O Radar Cívico usa o projeto Supabase `radar-bh`, que já guarda o radar de aluguel, num esquema separado: `civico`. Os dois dividem o limite de 500 MB do plano grátis.
- O pipeline entra como `civico_pipeline`, que só enxerga o `civico`. A `SUPABASE_SERVICE_KEY` abriria o projeto inteiro, então não é usada.
- Todas as tabelas têm RLS. Não há leitura pública até o site existir.
- As migrações são aplicadas uma a uma, pelo SQL Editor ou pelo conector do Supabase. **Não usar `supabase db push`**: o histórico de migrações do projeto é compartilhado com o radar de aluguel.
- A coluna `embedding` fica para a Fase 2, porque o tamanho do vetor depende do modelo escolhido. `demanda`, `oferta` e `nota` ficam para a Fase 3.
