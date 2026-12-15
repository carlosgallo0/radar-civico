# Radar Cívico — briefing para o Claude Code

Você vai construir comigo o **Radar Cívico**: um portal pessoal (e depois compartilhável com amigos) para eu acompanhar **política, economia e cultura** de Belo Horizonte e da região metropolitana (RMBH), depois Minas Gerais e Brasil. O objetivo é ler com calma, entender quem está fazendo o quê, quem "mexe ponteiro" (público e privado) e formar opinião. Um quarto pilar, **estilo de vida**, vem depois e é pessoal.

Anexos neste repositório:
- `docs/fontes_iniciais.yaml` — catálogo inicial de fontes, com pilares, instância, método de coleta e onda (MVP, V2, V3).
- `docs/visao.md` (opcional) — visão completa exportada do meu doc de backlog.

Leia os anexos antes de começar. **Antes de escrever código, me mostre o plano da Fase 1 em tópicos e as perguntas que bloqueiam.**

---

## Princípios (não negociáveis)

1. **Tudo que é recorrente roda na nuvem**, sem depender do meu computador. O computador é só para desenvolver.
2. **Custo baixo:** serviços gratuitos sempre que possível; IA barata (Haiku) para o volume e um modelo maior só para a síntese semanal.
3. **Respeito às fontes:** nunca contornar paywall, login ou captcha. De conteúdo pago, guardar só título, linha fina, link e data. Respeitar robots.txt e termos de uso, coletar com baixa frequência, User-Agent identificado com contato. Se uma fonte exigir login ou captcha, pare e me pergunte. *Atualizado em 15/12/2026:* órgãos públicos seguem a Lei de Acesso à Informação, e o robots.txt deles não proíbe ([ADR 0015](decisoes/0015-fontes-publicas-seguem-a-lai.md)).
4. **Pilares são lentes, não gavetas:** um item pode pertencer a vários pilares, com peso de 0 a 1 em cada. A fonte só sugere pilares prováveis; o conteúdo decide.
5. **Conectores independentes:** se um quebra, os outros seguem, e eu sou avisado.
6. **Equilíbrio editorial:** veículos de diferentes espectros políticos lado a lado; notícias boas e avanços também entram, não só problemas.
7. **LGPD:** dados de agentes públicos e empresas, sim; dados pessoais de cidadãos comuns, não.

## Stack (já decidida)

- **Python 3.12** para conectores e pipeline, com `uv`. Bibliotecas sugeridas: `httpx`, `selectolax` ou `beautifulsoup4`, `feedparser`, `pydantic`, `tenacity`, `anthropic`, `supabase`/`psycopg`.
- **GitHub Actions** com `schedule` (cron) e `workflow_dispatch` (disparo manual pelo celular) para rodar os conectores. Timeout por job, `concurrency` para não sobrepor execuções.
- **Supabase** (Postgres + pgvector + Storage) como banco central; migrações versionadas em `supabase/migrations`. Use o esquema `civico` (o Radar Imobiliário poderá usar outro esquema no mesmo projeto).
- **Claude API:** `claude-haiku-5-5` para classificar, resumir e extrair entidades (Batch API quando não for urgente); `claude-sonnet-5-5` só para a síntese semanal. Saídas em JSON validado com pydantic.
- **Site:** Astro estático no Cloudflare Pages, reconstruído ao fim de cada coleta (deploy hook). Leitura pública via chave anônima do Supabase com RLS somente leitura; escrita só pelo pipeline (service key em GitHub Secrets).
- **Alertas (fase 3):** bot do Telegram e e-mail semanal.

## Modelo de dados (mínimo)

- `source`: id, nome, tipo (`api`, `rss`, `html`, `instagram`, `dataset`), url, pilares_padrao[], instancia (`bh`, `rmbh`, `mg`, `br`), espectro (opcional, preenchido por mim), pago (bool), cron, ativo, notas.
- `run`: source_id, inicio, fim, status, itens_novos, erro, tokens_estimados.
- `raw_item`: source_id, url, hash (único), coletado_em, payload jsonb e/ou caminho no Storage.
- `item`: id, tipo (`noticia`, `ato_oficial`, `proposicao`, `lei`, `evento`, `indicador`, `post`), titulo, resumo, url, publicado_em, source_id, texto (só quando a licença permitir), relevancia_bh (0–3), embedding.
- `item_pilar` (item_id, pilar, peso 0–1), `item_tema` (item_id, tema), `item_territorio` (item_id, municipio, regional, bairro), `item_ator` (item_id, ator_id, papel).
- `ator`: pessoa, órgão, empresa, entidade ou partido — com página própria (vereadores, prefeito, secretarias, empresas relevantes).
- `pauta` (agrupamento de itens sobre o mesmo assunto: resumo, por_que_importa, status) e `pauta_item`.
- Fase 3: `demanda` (problema da cidade com território e evidência) e `oferta` (lei, programa, obra, verba), ligadas por `demanda_oferta` com status (`sem_resposta`, `em_tramitacao`, `em_execucao`, `entregue`).
- `nota`: minhas anotações e opiniões sobre item ou pauta (privadas, com login).

Upsert por hash para não duplicar.

## Estrutura do repositório

```
radar-civico/
  connectors/          # um módulo por fonte; interface comum
  pipeline/            # normalizar, deduplicar, enriquecer (Claude), agrupar em pautas
    prompts/           # prompts e taxonomia versionados
  site/                # Astro
  supabase/            # migrações e seeds
  .github/workflows/   # um workflow por grupo de fontes + saúde + backup
  docs/                # visão, fontes, decisões (ADR curtas)
  CLAUDE.md
```

Interface do conector: `name`, `fetch(since) -> list[RawItem]`, `parse(raw) -> list[Item]`. Testes com fixtures HTML/JSON salvas (sem rede nos testes) e um smoke test real diário.

## Fase 1 — fundação (faça agora)

1. Estrutura do repositório e `CLAUDE.md` com estes princípios, comandos e convenções.
2. Migração inicial do esquema `civico` no Supabase + seed da tabela `source` a partir de `docs/fontes_iniciais.yaml`.
3. Primeiro conector de ponta a ponta: **Google News RSS** com buscas sobre BH (ex.: "Câmara Municipal de Belo Horizonte", "Prefeitura de Belo Horizonte", "Belo Horizonte economia", "agenda cultural BH"), URL no formato `https://news.google.com/rss/search?q=<busca>&hl=pt-BR&gl=BR&ceid=BR:pt-419` → `raw_item` → `item`.
4. Workflow do GitHub Actions a cada 3 horas + disparo manual, gravando cada execução em `run`. Abrir issue automaticamente quando um conector falhar 2 vezes seguidas.
5. Workflow semanal de backup (`pg_dump`) e um commit diário de status (o cron de repositório público é desligado após 60 dias sem atividade).
6. `README` explicando os secrets: `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `ANTHROPIC_API_KEY`, `CLOUDFLARE_DEPLOY_HOOK`.

Critério de pronto: rodar 3 dias seguidos na nuvem sem erro.

## Fase 2 — MVP (BH)

- **Conectores:** CMBH (vereadores, proposições, pauta e resultado do plenário — raspagem educada do portal), DOM BH (atos do dia), notícias e agenda da PBH, RSS dos veículos locais, Agência Brasil e Agência Minas, Novo Caged (BH e RMBH), IBGE SIDRA (IPCA da RM de BH, PIB municipal, população), agenda da Secretaria Municipal de Cultura e de 3 teatros.
- **Enriquecimento com Haiku:** pesos por pilar, temas, território (até bairro quando houver), atores citados, resumo de 2 frases, relevância 0–3 para BH.
- **Pautas:** agrupar itens por embeddings + título; para manchetes de veículos pagos, procurar o mesmo assunto em fontes abertas já coletadas.
- **Síntese semanal com Sonnet:** 5–10 pautas, cada uma com "o que aconteceu", "por que importa", "quem está envolvido", "o que ler", mais uma seção de boas notícias e avanços.
- **Site v0:** páginas Semana, Câmara (hemiciclo das 41 cadeiras + página por vereador), Indicadores (cards com fonte e data), Agenda cultural (filtro de grátis), filtros por pilar e território.

Critério de pronto do MVP: 14 dias seguidos rodando sozinho, ≥ 90% das execuções OK.

## Fase 3 — escalar

RMBH (Querido Diário e portais municipais), ALMG, TSE, CNPJ (aberturas e fechamentos), Instagram pela Graph API (Business Discovery, só contas profissionais), radar do bairro (DOM e notícias filtrados por bairro, começando pelo Santo Antônio), oferta × demanda, notas pessoais com login, newsletter de cultura, Telegram, pilar Estilo de vida; depois MG e Brasil.

## Como trabalhar comigo

- Trabalhe em issues pequenas; um PR por conector, com testes.
- Nunca commitar segredos; usar GitHub Secrets e `.env.example`.
- Registrar o custo estimado de tokens por execução em `run`.
- Decisões de arquitetura viram ADRs curtas em `docs/decisoes/`.
- Quando uma fonte mudar o HTML e quebrar, abra uma issue com a fixture nova e proponha o ajuste.
