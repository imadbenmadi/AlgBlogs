#!/bin/bash
# MongoDB backup script — runs on the prod EC2, called by cron + GitHub Actions.
# Dumps from the PRIMARY replica, uploads to S3, auto-expires via S3 lifecycle.
# Usage: /opt/algblogs/backup.sh
set -euo pipefail

REGION=$(curl -s http://169.254.169.254/latest/meta-data/placement/region)
BUCKET=$(aws ssm get-parameter --name /algblogs/backup_bucket --query Parameter.Value --output text 2>/dev/null \
  || echo "algblogs-backups-prod")
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="/tmp/algblogs_${TIMESTAMP}.gz"

echo "[$(date -u +%FT%TZ)] Starting MongoDB backup..."
echo "  Source : mongo-primary:27017 (algblogs-rs)"
echo "  Target : s3://${BUCKET}/mongodb/${TIMESTAMP}/algblogs.gz"

# Dump from the primary replica container
docker exec \
  "$(docker compose -f /opt/algblogs/docker-compose.yml ps -q mongo-primary)" \
  mongodump --db algblogs --archive --gzip \
  > "${BACKUP_FILE}"

FILE_SIZE=$(du -sh "${BACKUP_FILE}" | cut -f1)
echo "  Size   : ${FILE_SIZE}"

# Upload to S3
aws s3 cp "${BACKUP_FILE}" \
  "s3://${BUCKET}/mongodb/${TIMESTAMP}/algblogs.gz" \
  --region "${REGION}" \
  --metadata "hostname=$(hostname),timestamp=${TIMESTAMP}"

rm -f "${BACKUP_FILE}"
echo "[$(date -u +%FT%TZ)] Backup complete: s3://${BUCKET}/mongodb/${TIMESTAMP}/algblogs.gz"