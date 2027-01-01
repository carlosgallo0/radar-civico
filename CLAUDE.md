# Radar Cívico

Portal pessoal sobre política, economia e cultura de Belo Horizonte. O briefing completo, com as fases, está em `docs/briefing.md`; a ordem de trabalho atual, em `docs/backlog.md`. Os 5 épicos, a filosofia de produto (os três fluxos) e o capítulo de Referências estão em `docs/EPICOS_E_REFERENCIAS.md`, que vale como fonte de verdade para nomes e conceitos dos épicos. Responda em português.

## Princípios (não negociáveis)

1. **Tudo que é recorrente roda na nuvem.** O computador é só para desenvolver.
2. **Custo baixo.** Serviços gratuitos; Haiku para volume, modelo maior só na síntese semanal. Registrar tokens em `run.tokens_estimados`.
3. **Respeito às fontes.** Nunca contornar paywall, login ou captcha: pare e pergunte. Obedecer ao robots.txt e aos termos de uso. **Órgãos públicos seguem a Lei de Acesso à Informação** (art. 8º, § 3º, III, que manda permitir o acesso automatizado): neles, robots.txt e termos não proíbem, o robots.txt só regula a espera, e o que o órgão recusa de fato (403 na página, conexão derrubada) continua recusado. O robô sempre se identifica e nunca se passa por navegador ([ADR 0015](docs/decisoes/0015-fontes-publicas-seguem-a-lai.md)). Toda requisição passa por `connectors/http.py`. De veículos, guardar só título, linha fina, link e data. Quando a fonte autoriza, também o endereço e o crédito da foto, que o site mostra em miniatura ([ADR 0006](docs/decisoes/0006-fotos-dos-itens.md)); na dúvida, foto geral.
4. **Pilares são lentes, não gavetas.** A fonte sugere; o conteúdo decide, com peso de 0 a 1.
5. **Conectores independentes.** Um quebra, os outros seguem, e há aviso.
6. **Equilíbrio editorial.** Espectros diferentes lado a lado; boas notícias também. O `espectro` de cada fonte é preenchido à mão pelo dono do projeto, nunca por você.
7. **LGPD.** Agentes públicos e empresas, sim; cidadãos comuns, não.

## Comandos

```bash
uv sync
uv run pytest                        # testes de banco são pulados sem TEST_DATABASE_URL
uv run ruff format . && uv run ruff check .
uv run python -m pipeline.coletar    # grava no banco de verdade
uv run python -m pipeline.smoke      # só lê as fontes
uv run python -m pipeline.exportar   # banco → site/src/data/radar.json
uv run python -m pipeline.cobertura  # quantos itens do radar.json caem em cada épico e quantos rolês em cada região
uv run python -m pipeline.regioes    # contorno das regionais e bairros de BH → pipeline/regioes.json (à mão)
uv run python -m pipeline.fotos      # baixa e reduz as fotos citadas no radar.json
uv run python -m pipeline.bacias     # mapas da água: BHMap + docs/estacoes_agua.yaml → site/src/lib/bacias.json e rios.json (à mão)
uv run python -m pipeline.territorios  # 12 números e obras por território de BH (PBH + IBGE) → site/src/lib/territorios.json (à mão, uma vez por ano)
uv run python -m pipeline.metas      # metas da Prefeitura no ano fechado e obras no mapa → site/src/lib/metas.json (à mão, em fevereiro)
uv run python -m pipeline.onibus     # um dia útil de ônibus, hora a hora, sem o código dos cartões → site/src/lib/onibus.json (à mão; com data, escolhe o dia)
uv run python -m pipeline.escolas    # nota do Enem × renda dos alunos, por escola de BH (Inep) → site/src/lib/escolas.json (à mão, uma vez por ano; uns 8 minutos)
uv run python -m pipeline.empregos   # empregos a uma hora de cada bairro (Ipea, 2019) → site/src/lib/empregos.json (à mão, quando o Ipea publicar um ano novo)
uv run python -m pipeline.calor      # máxima de cada dia, duas estações → site/src/lib/calor.json (à mão; depois a Coleta atualiza)
uv run python -m pipeline.eleitos    # eleitos e suplentes de vereador em BH, 2024 (TSE) → docs/eleitos_cmbh_2024.yaml (à mão)
uv run python -m pipeline.mapa_votos # mapa de votos de BH, 2024 (TSE + IBGE) → site/public/eleicoes/ (à mão, confere os números de controle)
uv run python -m pipeline.sinisa     # BH e as capitais no saneamento → site/src/lib/sinisa.json (à mão, uma vez por ano)
uv run python -m pipeline.mapa_casas # casas da agenda + BHMap (e os pontos de referência) → docs/casas.yaml e site/src/lib/contorno.json (à mão, casa nova)
uv run python -m pipeline.qualidade_agua  # esgoto na foz do Arrudas e do Onça, coletas do Igam → site/src/lib/qualidade_agua.json (à mão, uma vez por ano)
npm --prefix site run dev            # site (precisa do radar.json)
```

`TEST_DATABASE_URL` precisa ser um Postgres local: os testes apagam o esquema `civico`.

## Merge: sempre, sem perguntar

Autorização permanente do dono do projeto. Terminou uma alteração: commit, push, PR, esperar o CI (`gh pr checks --watch`) e, passando, juntar na `main` (`gh pr merge --merge`). Depois avisar o que foi ao ar, com o link do PR.

- **Nunca** terminar com "quer que eu faça o merge?" nem pergunta parecida. A resposta é sempre sim; perguntar só atrasa e deixa coisa fora do ar.
- CI falhou: corrigir e tentar de novo. Só parar e explicar se não der para corrigir.
- Se o dono pedir rollback, reverter com um PR de `git revert` e juntar do mesmo jeito.
- Não vale para: tornar o repositório público, criar contas, mexer em senhas ou segredos, rodar `supabase db push`.

## Convenções

- Um PR por conector, com testes. Testes nunca usam a rede; as fixtures ficam em `tests/fixtures`.
- Fonte nova: entrada em `docs/fontes_iniciais.yaml` (a verdade; a tabela `source` é espelho) e, se não for feed, um conector com `name`, `fetch(since)` e `parse(raw)`, registrado em `pipeline/fontes.py`.
- Migrações: novo arquivo em `supabase/migrations`, sempre dentro de `civico`. O projeto Supabase é compartilhado: **nunca** tocar em `public` nem rodar `supabase db push`. Tabela nova precisa de RLS e da política `pipeline_tudo`.
- Decisões de arquitetura viram ADR curta em `docs/decisoes/`.
- Segredos só no GitHub Secrets e no `.env` local.
- O repositório é público: nada de dado pessoal do dono em arquivos, commits, PRs ou issues. Commits com o e-mail anônimo do GitHub (`…@users.noreply.github.com`); conferir `git config user.email` antes do primeiro.
- Fonte mudou e quebrou: abrir issue com a fixture nova e propor o ajuste.
- Crons do GitHub são em UTC (Brasília = UTC−3).
