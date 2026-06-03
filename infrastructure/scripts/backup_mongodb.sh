#!/bin/bash
# Backup MongoDB to S3
# Usage: ./backup_mongodb.sh
# (Run via cron: 0 2 * * * /opt/algblogs/backup_mongodb.sh)

set -e

# Configuration
MONGODB_CONTAINER="mongo"
BACKUP_DIR="/tmp/mongodump"
S3_BUCKET="algblogs-mongodb-backups"
AWS_REGION="eu-central-1"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="mongodb_${TIMESTAMP}.tar.gz"

echo "[$(date)] Starting MongoDB backup..."

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Dump database from container
docker exec "$MONGODB_CONTAINER" mongodump \
  --db algblogs \
  --out "$BACKUP_DIR/algblogs_${TIMESTAMP}" \
  2>/dev/null || {
  echo "[ERROR] mongodump failed"
  exit 1
}

# Compress backup
cd "$BACKUP_DIR"
tar -czf "$BACKUP_FILE" "algblogs_${TIMESTAMP}/"

# Upload to S3
aws s3 cp "$BACKUP_FILE" "s3://${S3_BUCKET}/" \
  --region "$AWS_REGION" \
  --metadata "timestamp=${TIMESTAMP},hostname=$(hostname)" \
  || {
  echo "[ERROR] S3 upload failed"
  exit 1
}

# Clean up local backup
rm -rf "$BACKUP_DIR"

echo "[$(date)] Backup complete: s3://${S3_BUCKET}/${BACKUP_FILE}"

# Keep only last 30 days of backups
aws s3 ls "s3://${S3_BUCKET}/" --region "$AWS_REGION" | \
  awk '{print $4}' | \
  while read backup; do
    date_backup=$(echo "$backup" | cut -d_ -f2,3 | tr '_' ' ')
    date_backup_epoch=$(date -d "$date_backup" +%s 2>/dev/null || echo 0)
    date_cutoff_epoch=$(date -d "30 days ago" +%s)
    if [ "$date_backup_epoch" -lt "$date_cutoff_epoch" ]; then
      aws s3 rm "s3://${S3_BUCKET}/${backup}" --region "$AWS_REGION"
      echo "[$(date)] Deleted old backup: $backup"
    fi
  done

exit 0
