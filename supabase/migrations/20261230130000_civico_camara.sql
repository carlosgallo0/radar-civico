-- Radar Cívico: partidos e composição das casas legislativas (docs/modulo_camara_votos.md, seção 6).
-- Tudo com começo e fim: quem ocupa a cadeira, por qual partido, em que bloco e com que cargo.
-- Quem preenche é o pipeline (pipeline/composicao.py), refazendo a casa inteira a cada coleta.

-- Partidos ---------------------------------------------------------------------------------
-- Espelho de docs/partidos.yaml: a cor de cada partido mora num lugar só.

create table civico.partido (
  sigla     text primary key,          -- como o site escreve: "PL", "Podemos", "PCdoB"
  nome      text not null,
  numero    smallint unique,           -- o número da urna; os dois primeiros dígitos do voto
  cor       text not null check (cor ~ '^#[0-9a-f]{6}$'),
  cor_texto text not null check (cor_texto ~ '^#[0-9a-f]{6}$'),
  apelidos  text[] not null default '{}' -- como o TSE e as casas escrevem: "PODE", "PC do B"
);

-- De onde vem cada data. O Radar só começou a ler a Câmara de BH em 26/12/2026: antes disso,
-- ou a data vem de outra fonte, ou fica registrado que é a da primeira leitura.
--   posse:  o começo da legislatura (eleitos);
--   tse:    a eleição;
--   casa:   informada pela própria casa;
--   radar:  a leitura do Radar (início: "já estava em"; fim: "já tinha saído em");
--   manual: preenchida à mão, com link, em docs/composicao_ajustes.yaml.
-- Um domínio em vez de uma tabela: são poucas, e o texto da página depende delas.

create domain civico.origem_da_data as text
  check (value in ('posse', 'tse', 'casa', 'radar', 'manual'));

create domain civico.casa_legislativa as text
  check (value in ('cmbh', 'almg', 'camara', 'senado'));

-- Composição -------------------------------------------------------------------------------

create table civico.mandato (
  id            bigint generated always as identity primary key,
  ator_id       bigint not null references civico.ator (id) on delete cascade,
  casa          civico.casa_legislativa not null,
  condicao      text not null check (condicao in ('titular', 'suplente')),
  inicio        date not null,
  inicio_origem civico.origem_da_data not null,
  fim           date,                  -- vazio: em exercício
  fim_origem    civico.origem_da_data,
  sq_candidato  text,                  -- a candidatura no TSE
  check (fim is null or fim >= inicio),
  check ((fim is null) = (fim_origem is null))
);
create index mandato_casa on civico.mandato (casa, fim);
create index mandato_ator on civico.mandato (ator_id);

create table civico.filiacao (
  id            bigint generated always as identity primary key,
  ator_id       bigint not null references civico.ator (id) on delete cascade,
  partido       text not null references civico.partido (sigla) on update cascade,
  inicio        date not null,
  inicio_origem civico.origem_da_data not null,
  fim           date,
  fim_origem    civico.origem_da_data,
  check (fim is null or fim >= inicio),
  check ((fim is null) = (fim_origem is null))
);
create index filiacao_ator on civico.filiacao (ator_id);

create table civico.bloco_membro (
  id            bigint generated always as identity primary key,
  ator_id       bigint not null references civico.ator (id) on delete cascade,
  casa          civico.casa_legislativa not null,
  bloco         text not null,
  inicio        date not null,
  inicio_origem civico.origem_da_data not null,
  fim           date,
  fim_origem    civico.origem_da_data,
  check (fim is null or fim >= inicio),
  check ((fim is null) = (fim_origem is null))
);
create index bloco_membro_ator on civico.bloco_membro (ator_id);

create table civico.lideranca (
  id            bigint generated always as identity primary key,
  ator_id       bigint not null references civico.ator (id) on delete cascade,
  casa          civico.casa_legislativa not null,
  tipo          text not null,         -- como a casa escreve: "Líder de Governo", "Líder do Bloco X"
  inicio        date not null,
  inicio_origem civico.origem_da_data not null,
  fim           date,
  fim_origem    civico.origem_da_data,
  check (fim is null or fim >= inicio),
  check ((fim is null) = (fim_origem is null))
);
create index lideranca_ator on civico.lideranca (ator_id);

-- Acesso: o mesmo das outras tabelas (RLS e a política pipeline_tudo). -----------------------

grant select, insert, update, delete on
  civico.partido, civico.mandato, civico.filiacao, civico.bloco_membro, civico.lideranca
  to civico_pipeline;
grant select on all sequences in schema civico to civico_pipeline;
grant usage on domain civico.origem_da_data, civico.casa_legislativa to civico_pipeline;

do $$
declare
  t text;
begin
  foreach t in array array['partido', 'mandato', 'filiacao', 'bloco_membro', 'lideranca'] loop
    execute format('alter table civico.%I enable row level security', t);
    execute format(
      'create policy pipeline_tudo on civico.%I for all to civico_pipeline using (true) with check (true)', t);
  end loop;
end
$$;
