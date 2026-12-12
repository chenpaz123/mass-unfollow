#!/usr/bin/env bash
set -euo pipefail

# ForgeStack PostgreSQL backup script for app_db
# Usage: ./scripts/backup.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
BACKUP_DIR="${ROOT_DIR}/backups"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
OUT_FILE="${BACKUP_DIR}/forgestack_app_db_${TIMESTAMP}.sql.gz"

mkdir -p "${BACKUP_DIR}"

if [ -f "${ROOT_DIR}/.env" ]; then
  set -a
  # shellcheck disable=SC1091
  source "${ROOT_DIR}/.env"
  set +a
fi

PG_USER="${POSTGRES_USER:-forgestack}"
PG_DB="${POSTGRES_DB:-app_db}"

echo "Backing up PostgreSQL database '${PG_DB}' to ${OUT_FILE}..."
docker compose -f "${ROOT_DIR}/docker-compose.yml" exec -T postgres   pg_dump -U "${PG_USER}" -d "${PG_DB}" --clean --if-exists | gzip > "${OUT_FILE}"

echo "Backup complete: $(du -h "${OUT_FILE}" | cut -f1)"
