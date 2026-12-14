#!/usr/bin/env bash
# Replaces the current data with a backup: scripts/restore.sh backups/<date>
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1

source="${1:?Usage: scripts/restore.sh backups/<date>}"
[ -s "$source/database.dump" ] && [ -f "$source/papers.tar" ] \
  || { echo "$source is not a complete backup" >&2; exit 1; }

read -r -p "This replaces all current data with $source. Type yes to go on: " answer
[ "$answer" = yes ] || { echo "Nothing was changed"; exit 1; }

docker compose stop worker frontend
docker compose exec -T db sh -c \
  'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner --single-transaction' \
  < "$source/database.dump"
docker compose exec -T backend python -m app.cli migrate
docker compose exec -T backend python -m app.cli import-files < "$source/papers.tar"
docker compose up -d
docker compose exec -T backend python -m app.cli reprocess-all
echo "Restored. The papers are being indexed again in the background."
