#!/usr/bin/env bash
# Copia o esquema civico para um arquivo e confere se a cópia tem dados.
# Uso: CIVICO_DB_URL=... scripts/backup.sh civico.dump
set -euo pipefail

arquivo="$1"
: "${CIVICO_DB_URL:?Defina CIVICO_DB_URL}"
IMAGEM=postgres:17-alpine # mesma versão maior do Supabase

# --enable-row-security: o usuário do pipeline não ignora a RLS, mas tem política de ver tudo.
docker run --rm --network host -e CIVICO_DB_URL "$IMAGEM" \
  sh -c 'pg_dump "$CIVICO_DB_URL" --schema=civico --enable-row-security --format=custom' > "$arquivo"

fontes=$(docker run --rm -i "$IMAGEM" pg_restore --data-only --table=source --file=- < "$arquivo" |
  grep -c "estado_de_minas" || true)
if [ "$fontes" -eq 0 ]; then
  echo "O backup saiu sem as fontes: algo está errado." >&2
  exit 1
fi
echo "Backup ok: $(du -h "$arquivo" | cut -f1)"
