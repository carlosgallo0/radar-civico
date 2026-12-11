# Radar Cívico

Política, economia e cultura de Belo Horizonte, num lugar só.

Umas 4 vezes por dia, o GitHub Actions lê as fontes ativas de [docs/fontes_iniciais.yaml](docs/fontes_iniciais.yaml) e grava no Supabase. O resumo do dia fica em [docs/status.md](docs/status.md).

## Ligar a nuvem

### 1. Criar a senha do banco

No Supabase, projeto `radar-bh`, abra o **SQL Editor** e rode, com uma senha longa só de letras e números:

```sql
alter role civico_pipeline password 'SUA-SENHA';
```

Depois clique em **Connect → Session pooler** e copie o endereço. Troque o usuário e a senha para ficar assim:

```
postgresql://civico_pipeline.zfjadvhhpaftlgfxwsww:SUA-SENHA@aws-X-sa-east-1.pooler.supabase.com:5432/postgres
```

### 2. Cadastrar os secrets

No GitHub, em **Settings → Secrets and variables → Actions**:

| Secret | O que é | Quando |
|---|---|---|
| `CIVICO_DB_URL` | O endereço montado acima | Agora |
| `CONTATO_COLETA` | Alias de e-mail ou página de contato; **as fontes veem** | Agora |
| `ANTHROPIC_API_KEY` | Chave da API do Claude | Fase 2 |
| `CLOUDFLARE_API_TOKEN` | Permissão para publicar o site (*Cloudflare Pages: Edit*) | Para publicar |
| `CLOUDFLARE_ACCOUNT_ID` | Número da conta no Cloudflare | Para publicar |

### 3. Rodar

Em **Actions → Coleta → Run workflow**. Funciona também pelo app do GitHub no celular.

## Workflows

| Workflow | Quando | O que faz |
|---|---|---|
| Coleta | Tenta a cada 3 h; lê cada fonte a cada 5 h ou mais | Lê as fontes. Se uma falha 2 vezes seguidas, abre uma issue; quando volta, fecha. |
| Site | Depois de cada coleta | Monta o site e o publica no Cloudflare Pages. Sem os secrets do Cloudflare, só monta. |
| Diário | 7h40 | Testa as fontes de verdade e faz o commit de status. |
| Backup | Domingo, 3h30 | Guarda uma cópia do esquema `civico` por 90 dias. |
| CI | A cada PR | Testes. |

## Pausar ou ligar uma fonte

Troque `ativo` em [docs/fontes_iniciais.yaml](docs/fontes_iniciais.yaml).

## Restaurar um backup

Baixe o artefato em **Actions → Backup** e rode, com a conexão do usuário `postgres`:

```bash
pg_restore --clean --if-exists --no-owner --dbname "ENDERECO" civico.dump
```
