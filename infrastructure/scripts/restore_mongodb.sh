#!/bin/bash
# Restore MongoDB from S3 backup
# Usage: ./restore_mongodb.sh <backup_filename>
# Example: ./restore_mongodb.sh mongodb_20260601_140000.tar.gz

set -e

if [ -z "$1" ]; then
  echo "Usage: $0 <backup_filename>"
  echo "Available backups:"
  aws s3 ls "s3://algblogs-mongodb-backups/" --region eu-central-1
  exit 1
fi

BACKUP_FILE="$1"
MONGODB_CONTAINER="mongo"
S3_BUCKET="algblogs-mongodb-backups"
AWS_REGION="eu-central-1"
RESTORE_DIR="/tmp/mongorestore"

echo "[$(date)] Starting MongoDB restore from: $BACKUP_FILE"

# Create restore directory
mkdir -p "$RESTORE_DIR"

# Download from S3
echo "[$(date)] Downloading backup from S3..."
aws s3 cp "s3://${S3_BUCKET}/${BACKUP_FILE}" "$RESTORE_DIR/" \
  --region "$AWS_REGION"

# Extract backup
echo "[$(date)] Extracting backup..."
cd "$RESTORE_DIR"
tar -xzf "$BACKUP_FILE"

# Get the extracted directory name
EXTRACTED_DIR=$(ls -d algblogs_* 2>/dev/null | head -1)
if [ -z "$EXTRACTED_DIR" ]; then
  echo "[ERROR] Could not find extracted directory"
  exit 1
fi

# Drop existing database (CAREFUL!)
echo "[WARNING] About to DROP existing 'algblogs' database in 10 seconds..."
echo "[WARNING] Press Ctrl+C to cancel, or wait to continue..."
sleep 10

docker exec "$MONGODB_CONTAINER" mongod \
  --eval "db.getSiblingDB('algblogs').dropDatabase()" \
  2>/dev/null || true

# Restore from dump
echo "[$(date)] Restoring database..."
docker exec -i "$MONGODB_CONTAINER" mongorestore \
  --db algblogs \
  --archive < <(cat "$RESTORE_DIR/$EXTRACTED_DIR/algblogs.bson") \
  2>/dev/null || {
  # Alternative: copy files into container and restore
  docker cp "$RESTORE_DIR/$EXTRACTED_DIR/algblogs" "$MONGODB_CONTAINER:/restore_data/"
  docker exec "$MONGODB_CONTAINER" mongorestore \
    --db algblogs \
    /restore_data/algblogs/
}

# Clean up
rm -rf "$RESTORE_DIR"

echo "[$(date)] Restore complete!"
echo "[$(date)] Verify data: docker exec $MONGODB_CONTAINER mongosh algblogs --eval 'db.stats()'"

exit 0
