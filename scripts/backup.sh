#!/usr/bin/env bash
# Saves the database and the PDFs to backups/<date>/. The search index is not saved:
# restore.sh builds it again. Works on Linux, macOS and Git Bash on Windows.
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1

target="backups/$(date +%Y-%m-%d_%H%M%S)"
mkdir -p "$target"

docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB"' \
  > "$target/database.dump"
docker compose exec -T backend python -m app.cli export-files > "$target/papers.tar"

echo "Saved to $target"
