#!/bin/bash
# MongoDB restore script — pulls a backup from S3 and restores it.
# Can be used manually OR called by the staging deploy workflow.
#
# Usage:
#   ./restore_mongodb.sh                          → lists available backups
#   ./restore_mongodb.sh mongodb/20260601_020000/algblogs.gz   → restores that backup
set -euo pipefail

REGION=$(curl -s http://169.254.169.254/latest/meta-data/placement/region 2>/dev/null \
  || echo "eu-central-1")
BUCKET=$(aws ssm get-parameter --name /algblogs/backup_bucket --query Parameter.Value --output text 2>/dev/null \
  || echo "algblogs-backups-prod")

# ── No argument → list available backups ──────────────────────────────────────
if [ -z "${1:-}" ]; then
  echo "Available backups in s3://${BUCKET}/mongodb/"
  echo ""
  aws s3 ls "s3://${BUCKET}/mongodb/" --region "${REGION}" --recursive \
    | sort | tail -20 | awk '{print "  " $NF}'
  echo ""
  echo "Usage: $0 mongodb/<timestamp>/algblogs.gz"
  exit 0
fi

S3_KEY="$1"
LOCAL="/tmp/restore_$(date +%s).gz"

echo "[$(date -u +%FT%TZ)] Downloading s3://${BUCKET}/${S3_KEY} ..."
aws s3 cp "s3://${BUCKET}/${S3_KEY}" "${LOCAL}" --region "${REGION}"

echo ""
echo "⚠  WARNING: This will DROP the 'algblogs' database and restore from backup."
echo "   Backup : s3://${BUCKET}/${S3_KEY}"
echo ""
printf "Continue? [y/N] "
read -r confirm
if [ "${confirm}" != "y" ] && [ "${confirm}" != "Y" ]; then
  rm -f "${LOCAL}"
  echo "Cancelled."
  exit 0
fi

echo "[$(date -u +%FT%TZ)] Restoring into mongo-primary (drop + restore)..."
docker exec -i \
  "$(docker compose -f /opt/algblogs/docker-compose.yml ps -q mongo-primary)" \
  mongorestore --archive --gzip --drop --nsInclude="algblogs.*" < "${LOCAL}"

rm -f "${LOCAL}"
echo "[$(date -u +%FT%TZ)] Restore complete."
echo "Verify: docker exec \$(docker compose -f /opt/algblogs/docker-compose.yml ps -q mongo-primary) \\"
echo "          mongosh algblogs --eval 'db.stats()'"