# 0020. Composição das casas com começo e fim, e o TSE antes da Fase 3

**Data:** 30/12/2026

## Contexto

O [módulo Câmara e votos](../modulo_camara_votos.md) pede o plenário de BH com quem ocupa cada cadeira, por qual partido, em que bloco e desde quando, e mais adiante o voto de cada vereador. Até aqui, os vereadores só existiam como retrato do dia (`cmbh_vereadores`, desde 26/12/2026), sem passado. O TSE estava na Fase 3 do briefing.

## Decisão

- **Tabelas novas** em `civico` (migração `20261230130000_civico_camara.sql`): `partido`, `mandato`, `filiacao`, `bloco_membro` e `lideranca`, ligadas a `ator`. Cada linha tem começo e fim e diz de onde veio cada data: `posse`, `tse`, `casa`, `radar` (a leitura do Radar: "já estava em", "já tinha saído em") ou `manual`. O dono pediu a migração já na Entrega 1.
- **Cores dos partidos** em `docs/partidos.yaml`, espelhado na tabela `partido`, como `fontes_iniciais.yaml` e `source`. Nenhum componente tem cor de partido própria; um teste confere o contraste do texto.
- **O TSE entra agora**, só com o que a composição precisa: os eleitos e os 5 primeiros suplentes de cada lista de 2024 (`pipeline/eleitos.py`, à mão, uma vez por eleição). O resultado, pequeno, vai para `docs/eleitos_cmbh_2024.yaml`; os arquivos brutos (125 MB) não entram no repositório. Os totais batem com os números de controle do dossiê.
- **`pipeline/composicao.py`** cruza a eleição com todos os retratos e refaz a Câmara inteira nas tabelas ao fim de cada coleta. O nome de urna que não bate com o nome parlamentar vai em `docs/composicao_ajustes.yaml`.
- **O mapa de votos** (Entrega 2, `pipeline/mapa_votos.py`) segue o Anexo A do dossiê: células de Voronoi dos locais de votação, recortadas no limite do IBGE, e os votos de cada uma. Também roda à mão, uma vez por eleição, e grava JSON estático em `site/public/eleicoes/` (cerca de 390 KB compactados). Os números de controle ficam no código e só se grava quando todos batem; um teste confere a saída publicada contra eles. `shapely` e `pyproj` entram só no grupo `dev`: a coleta diária não os instala.
- **O site lê das tabelas.** Antes de a migração ser aplicada, ou da primeira carga, a exportação monta o mesmo resultado direto dos retratos e avisa.

## Consequências

- A migração precisa ser aplicada à mão no Supabase (nunca `supabase db push`). Até lá, nada quebra.
- Mudanças antes de 26/12/2026 só aparecem pela diferença entre a eleição e o primeiro retrato, com a data desse retrato. Datas exatas (posse de suplente, troca de partido) entram pela casa ou à mão, quando houver fonte.
- Suplente que nunca esteve entre os 5 primeiros da lista, ou nome parlamentar novo, faz um teste falhar: ajustar o arquivo de nomes ou refazer a carga do TSE com mais suplentes.
- Os votos de cada vereador (Entrega 3) vão se ligar a `ator` pela mesma chave.
