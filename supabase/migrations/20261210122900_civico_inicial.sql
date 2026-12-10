-- Radar Cívico: esquema inicial.
-- O projeto Supabase é compartilhado com o radar de aluguel: tudo aqui fica dentro de `civico`.

create schema if not exists civico;
revoke all on schema civico from public;

-- Usuário do pipeline. Nasce sem senha (não consegue entrar) até você definir uma; ver README.
do $$
begin
  if not exists (select 1 from pg_roles where rolname = 'civico_pipeline') then
    create role civico_pipeline login connection limit 10;
  end if;
end
$$;

-- Fontes e coleta --------------------------------------------------------------------------

create table civico.source (
  id             text primary key,
  nome           text not null,
  tipo           text not null check (tipo in ('api', 'rss', 'html', 'instagram', 'dataset', 'derivado')),
  url            text,
  pilares_padrao text[] not null default '{}'
                 check (pilares_padrao <@ array['politica', 'economia', 'cultura', 'demanda', 'estilo_de_vida']),
  instancias     text[] not null default '{}'
                 check (instancias <@ array['bairro', 'bh', 'rmbh', 'mg', 'br']),
  espectro       text check (espectro in ('esquerda', 'centro', 'direita', 'institucional')),
  pago           boolean,
  cron           text,
  onda           text check (onda in ('MVP', 'V2', 'V3')),
  ativo          boolean not null default false,
  notas          text,
  atualizado_em  timestamptz not null default now()
);

create table civico.run (
  id               bigint generated always as identity primary key,
  source_id        text not null references civico.source (id),
  inicio           timestamptz not null default now(),
  fim              timestamptz,
  status           text not null default 'rodando' check (status in ('rodando', 'ok', 'erro')),
  itens_lidos      integer not null default 0,
  itens_novos      integer not null default 0,
  erro             text,
  tokens_estimados integer not null default 0
);
create index run_source_inicio on civico.run (source_id, inicio desc);

create table civico.raw_item (
  id              bigint generated always as identity primary key,
  source_id       text not null references civico.source (id),
  url             text not null,
  hash            text not null unique,
  coletado_em     timestamptz not null default now(),
  payload         jsonb,
  caminho_storage text
);
create index raw_item_source_coletado on civico.raw_item (source_id, coletado_em desc);

-- Itens e lentes ---------------------------------------------------------------------------

create table civico.item (
  id            bigint generated always as identity primary key,
  hash          text not null unique,
  tipo          text not null
                check (tipo in ('noticia', 'ato_oficial', 'proposicao', 'lei', 'evento', 'indicador', 'post')),
  titulo        text not null,
  linha_fina    text,           -- como veio da fonte
  resumo        text,           -- escrito pela IA (fase 2)
  url           text not null,
  publicado_em  timestamptz,
  source_id     text not null references civico.source (id),
  texto         text,           -- só quando a licença permitir
  relevancia_bh smallint check (relevancia_bh between 0 and 3),
  criado_em     timestamptz not null default now(),
  atualizado_em timestamptz not null default now()
);
create index item_publicado on civico.item (publicado_em desc);
create index item_source_publicado on civico.item (source_id, publicado_em desc);

create table civico.item_pilar (
  item_id bigint not null references civico.item (id) on delete cascade,
  pilar   text not null check (pilar in ('politica', 'economia', 'cultura', 'demanda', 'estilo_de_vida')),
  peso    numeric(3, 2) not null check (peso between 0 and 1),
  primary key (item_id, pilar)
);

create table civico.item_tema (
  item_id bigint not null references civico.item (id) on delete cascade,
  tema    text not null,
  primary key (item_id, tema)
);

create table civico.item_territorio (
  id        bigint generated always as identity primary key,
  item_id   bigint not null references civico.item (id) on delete cascade,
  municipio text,
  regional  text,
  bairro    text,
  unique nulls not distinct (item_id, municipio, regional, bairro)
);

create table civico.ator (
  id     bigint generated always as identity primary key,
  slug   text not null unique,
  nome   text not null,
  tipo   text not null check (tipo in ('pessoa', 'orgao', 'empresa', 'entidade', 'partido')),
  resumo text,
  url    text
);

create table civico.item_ator (
  item_id bigint not null references civico.item (id) on delete cascade,
  ator_id bigint not null references civico.ator (id) on delete cascade,
  papel   text not null default 'citado',
  primary key (item_id, ator_id, papel)
);
create index item_ator_ator on civico.item_ator (ator_id);

create table civico.pauta (
  id              bigint generated always as identity primary key,
  titulo          text not null,
  resumo          text,
  por_que_importa text,
  status          text not null default 'aberta' check (status in ('aberta', 'acompanhando', 'encerrada')),
  criado_em       timestamptz not null default now(),
  atualizado_em   timestamptz not null default now()
);

create table civico.pauta_item (
  pauta_id bigint not null references civico.pauta (id) on delete cascade,
  item_id  bigint not null references civico.item (id) on delete cascade,
  primary key (pauta_id, item_id)
);
create index pauta_item_item on civico.pauta_item (item_id);

-- Acesso: RLS em tudo; só o pipeline entra. A leitura pública será aberta junto com o site. ---

grant usage on schema civico to civico_pipeline;
grant select, insert, update, delete on all tables in schema civico to civico_pipeline;
grant select on all sequences in schema civico to civico_pipeline; -- necessário para o pg_dump

do $$
declare
  t text;
begin
  for t in select tablename from pg_tables where schemaname = 'civico' loop
    execute format('alter table civico.%I enable row level security', t);
    execute format(
      'create policy pipeline_tudo on civico.%I for all to civico_pipeline using (true) with check (true)', t);
  end loop;
end
$$;
