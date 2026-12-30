#!/usr/bin/env bash
# GO StudentOS PostgreSQL Backup & DPDP Retention Script
# Usage: ./scripts/backup_postgres.sh
# Requires: PGHOST, PGUSER, PGDATABASE (or DATABASE_URL), BACKUP_DIR, BACKUP_RETENTION_DAYS

set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-./backups/postgres}"
BACKUP_RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"

mkdir -p "$BACKUP_DIR"

OUT_FILE="${BACKUP_DIR}/studentos_${TIMESTAMP}.sql.gz"

if [ -n "${DATABASE_URL:-}" ]; then
  pg_dump "$DATABASE_URL" | gzip -9 > "$OUT_FILE"
else
  pg_dump "${POSTGRES_DB:-studentos}" | gzip -9 > "$OUT_FILE"
fi

chmod 600 "$OUT_FILE"
echo "Created backup: $OUT_FILE"

# Prune backups older than configured retention period (matches DPDP backup retention disclosure)
find "$BACKUP_DIR" -type f -name "studentos_*.sql.gz" -mtime +"$BACKUP_RETENTION_DAYS" -delete
echo "Pruned backups older than ${BACKUP_RETENTION_DAYS} days."
