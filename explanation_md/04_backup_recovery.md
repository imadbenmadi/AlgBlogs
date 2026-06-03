# Database Backup & Disaster Recovery

**Critical for**: Business continuity, data safety  
**Problem**: MongoDB on EC2 instance only (one point of failure)  
**Solution**: Daily automated backups to S3 + restore procedure

---

## Why Backups Matter

**Disaster scenarios**:

1. **EC2 instance fails**
    - Hardware corrupted
    - Running out of disk space
    - Network issues
    - Manual deletion by mistake

2. **MongoDB corrupted**
    - Bad data written by bug
    - Storage corruption

3. **Ransomware/Hack**
    - Attacker deletes data
    - Encryption attack

4. **Developer mistake**
    - Wrong migration script
    - Accidental `db.dropDatabase()`

**Without backups**: All user data LOST  
**With backups**: Restore to 24 hours ago in ~5 minutes

---

## Backup Strategy

```
Every day at 2 AM (UTC):
    ↓
EC2 runs: mongodump (exports database)
    ↓
Create tar.gz (compress)
    ↓
Upload to S3: s3://algblogs-mongodb-backups/
    ↓
Keep: Last 30 days only (auto-delete old backups)
    ↓
S3 versioning enabled (recover individual files)
```

**Cost**: ~$0.50/month (negligible)

**Retention**: 30 days is standard

---

## Step 1: Create S3 Bucket for Backups

**File**: `infrastructure/terraform_app/s3.tf` (CREATE NEW)

```hcl
# S3 bucket for MongoDB backups
resource "aws_s3_bucket" "mongodb_backups" {
  bucket = "algblogs-mongodb-backups-${data.aws_caller_identity.current.account_id}"

  tags = {
    Name = "MongoDB Backups"
  }
}

# Enable versioning (recover individual file versions)
resource "aws_s3_bucket_versioning" "mongodb_backups" {
  bucket = aws_s3_bucket.mongodb_backups.id

  versioning_configuration {
    status = "Enabled"
  }
}

# Enable encryption
resource "aws_s3_bucket_server_side_encryption_configuration" "mongodb_backups" {
  bucket = aws_s3_bucket.mongodb_backups.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# Block public access
resource "aws_s3_bucket_public_access_block" "mongodb_backups" {
  bucket = aws_s3_bucket.mongodb_backups.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Output bucket name
output "backup_bucket_name" {
  value = aws_s3_bucket.mongodb_backups.id
}

# Add to EC2 IAM role (allow S3 access)
resource "aws_iam_role_policy" "ec2_s3_backup" {
  name = "ec2-s3-backup-policy"
  role = aws_iam_role.ec2_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:PutObject",
          "s3:GetObject",
          "s3:DeleteObject",
          "s3:ListBucket",
        ]
        Resource = [
          aws_s3_bucket.mongodb_backups.arn,
          "${aws_s3_bucket.mongodb_backups.arn}/*",
        ]
      }
    ]
  })
}
```

---

## Step 2: Backup Script (On EC2)

**File**: `infrastructure/scripts/backup_mongodb.sh`

```bash
#!/bin/bash
# MongoDB backup to S3
# Run daily via cron: 0 2 * * * /opt/algblogs/backup_mongodb.sh

set -e

# Configuration
MONGODB_CONTAINER="mongo"
BACKUP_DIR="/tmp/mongodump"
S3_BUCKET="algblogs-mongodb-backups-123456789"  # Replace with actual bucket
AWS_REGION="eu-central-1"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="mongodb_${TIMESTAMP}.tar.gz"

echo "[$(date)] Starting MongoDB backup..."

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Dump database from MongoDB container
echo "[$(date)] Dumping MongoDB database..."
docker exec "$MONGODB_CONTAINER" mongodump \
  --db algblogs \
  --out "$BACKUP_DIR/algblogs_${TIMESTAMP}" \
  2>/dev/null || {
  echo "[ERROR] mongodump failed"
  exit 1
}

# Compress backup
echo "[$(date)] Compressing backup..."
cd "$BACKUP_DIR"
tar -czf "$BACKUP_FILE" "algblogs_${TIMESTAMP}/"

# Upload to S3
echo "[$(date)] Uploading to S3..."
aws s3 cp "$BACKUP_FILE" "s3://${S3_BUCKET}/" \
  --region "$AWS_REGION" \
  --metadata "timestamp=${TIMESTAMP},hostname=$(hostname)" \
  || {
  echo "[ERROR] S3 upload failed"
  exit 1
}

echo "[$(date)] Backup uploaded: s3://${S3_BUCKET}/${BACKUP_FILE}"

# Clean up local backup
rm -rf "$BACKUP_DIR"

# Delete backups older than 30 days
echo "[$(date)] Cleaning up old backups..."
aws s3 ls "s3://${S3_BUCKET}/" --region "$AWS_REGION" | awk '{print $4}' | while read backup; do
  # Extract date from filename: mongodb_20260601_140000.tar.gz
  date_str=$(echo "$backup" | sed 's/mongodb_\([0-9]*\)_\([0-9]*\).tar.gz/\1 \2/' | tr '_' ' ')

  # Calculate age
  backup_epoch=$(date -d "$date_str" +%s 2>/dev/null || echo 0)
  cutoff_epoch=$(date -d "30 days ago" +%s)

  if [ "$backup_epoch" -lt "$cutoff_epoch" ]; then
    aws s3 rm "s3://${S3_BUCKET}/${backup}" --region "$AWS_REGION"
    echo "[$(date)] Deleted old backup: $backup"
  fi
done

echo "[$(date)] Backup complete!"
exit 0
```

---

## Step 3: Setup Cron Job (Automatic Daily Backup)

**On EC2** (via GitHub Actions or manual SSH):

```bash
# SSH to EC2
aws ssm start-session --target i-0123456789abcdef0

# On EC2 instance:
sudo nano /opt/algblogs/backup_mongodb.sh
# Paste the backup script above
# Ctrl+X, Y, Enter to save

# Make executable
sudo chmod +x /opt/algblogs/backup_mongodb.sh

# Add to cron (run daily at 2 AM UTC)
sudo crontab -e

# Add this line:
# 0 2 * * * /opt/algblogs/backup_mongodb.sh >> /var/log/algblogs_backup.log 2>&1
```

**Verify**:

```bash
sudo crontab -l
# Should show the backup job
```

---

## Step 4: Restore Script (When Disaster Strikes)

**File**: `infrastructure/scripts/restore_mongodb.sh`

```bash
#!/bin/bash
# MongoDB restore from S3 backup
# Usage: ./restore_mongodb.sh mongodb_20260601_020000.tar.gz

set -e

if [ -z "$1" ]; then
  echo "Usage: $0 <backup_filename>"
  echo ""
  echo "Available backups:"
  aws s3 ls s3://algblogs-mongodb-backups-123456789/ --region eu-central-1 | awk '{print $4}'
  exit 1
fi

BACKUP_FILE="$1"
MONGODB_CONTAINER="mongo"
S3_BUCKET="algblogs-mongodb-backups-123456789"  # Same bucket name
AWS_REGION="eu-central-1"
RESTORE_DIR="/tmp/mongorestore"

echo "[$(date)] Starting MongoDB restore from: $BACKUP_FILE"

# Create restore directory
mkdir -p "$RESTORE_DIR"

# Download from S3
echo "[$(date)] Downloading backup from S3..."
aws s3 cp "s3://${S3_BUCKET}/${BACKUP_FILE}" "$RESTORE_DIR/" \
  --region "$AWS_REGION" || {
  echo "[ERROR] Download failed"
  exit 1
}

# Extract backup
echo "[$(date)] Extracting backup..."
cd "$RESTORE_DIR"
tar -xzf "$BACKUP_FILE"

# Get extracted directory name
EXTRACTED_DIR=$(ls -d algblogs_* 2>/dev/null | head -1)
if [ -z "$EXTRACTED_DIR" ]; then
  echo "[ERROR] Could not find extracted directory"
  exit 1
fi

# ⚠️  WARNING
echo ""
echo "⚠️  WARNING: About to DROP existing database 'algblogs'"
echo "⚠️  This will DELETE all current data!"
echo "⚠️  Press Ctrl+C to cancel, or wait 10 seconds to continue..."
echo ""
sleep 10

# Drop existing database
echo "[$(date)] Dropping existing 'algblogs' database..."
docker exec "$MONGODB_CONTAINER" mongosh algblogs \
  --eval "db.dropDatabase()" 2>/dev/null || true

# Restore from dump
echo "[$(date)] Restoring database from backup..."
docker exec -i "$MONGODB_CONTAINER" mongorestore \
  --db algblogs \
  "$RESTORE_DIR/$EXTRACTED_DIR/algblogs/" \
  || {
  echo "[ERROR] Restore failed"
  exit 1
}

# Cleanup
rm -rf "$RESTORE_DIR"

echo "[$(date)] Restore complete!"
echo "[$(date)] Verifying data..."
docker exec "$MONGODB_CONTAINER" mongosh algblogs \
  --eval "db.stats()" | head -20

echo ""
echo "✅ Data restored successfully!"
exit 0
```

---

## Step 5: Test Restore Procedure

**Monthly** (recommended):

```bash
# List available backups
aws s3 ls s3://algblogs-mongodb-backups/ --region eu-central-1

# Pick latest backup
# Example: mongodb_20260601_020000.tar.gz

# TEST restore to staging (NOT production!)
ssh -i your-key.pem ec2-user@staging-instance
./restore_mongodb.sh mongodb_20260601_020000.tar.gz

# Verify data looks correct
docker exec mongo mongosh algblogs --eval "db.posts.countDocuments()"
# Should return a number > 0
```

---

## Step 6: GitHub Actions Automated Backup

**File**: `.github/workflows/backup.yml` (CREATE NEW)

```yaml
name: Daily MongoDB Backup

on:
    schedule:
        # Every day at 2 AM UTC
        - cron: '0 2 * * *'
    workflow_dispatch: # Manual trigger

jobs:
    backup:
        runs-on: ubuntu-latest
        steps:
            - name: Backup MongoDB to S3
              env:
                  AWS_ROLE_ARN: ${{ secrets.AWS_ROLE_ARN }}
                  AWS_REGION: eu-central-1
                  INSTANCE_ID: i-prod-instance-id # Get from Terraform output
              run: |
                  # Assume role
                  CREDENTIALS=$(aws sts assume-role-with-web-identity \
                    --role-arn "$AWS_ROLE_ARN" \
                    --role-session-name backup \
                    --web-identity-token "$GITHUB_TOKEN" \
                    --duration-seconds 900 \
                    --query 'Credentials.[AccessKeyId,SecretAccessKey,SessionToken]' \
                    --output text)

                  export AWS_ACCESS_KEY_ID=$(echo $CREDENTIALS | awk '{print $1}')
                  export AWS_SECRET_ACCESS_KEY=$(echo $CREDENTIALS | awk '{print $2}')
                  export AWS_SESSION_TOKEN=$(echo $CREDENTIALS | awk '{print $3}')

                  # Run backup script on EC2 via SSM
                  aws ssm send-command \
                    --document-name "AWS-RunShellScript" \
                    --parameters "commands=['/opt/algblogs/backup_mongodb.sh']" \
                    --instance-ids "$INSTANCE_ID" \
                    --region "$AWS_REGION"

                  echo "✅ Backup initiated!"

            - name: Notify Slack (on failure)
              if: failure()
              uses: slackapi/slack-github-action@v1
              with:
                  payload: |
                      {"text": "⚠️ MongoDB backup failed: ${{ github.server_url }}/${{ github.repository }}/actions/runs/${{ github.run_id }}"}
```

---

## Monitoring Backups

**Check backup status**:

```bash
# List all backups
aws s3 ls s3://algblogs-mongodb-backups/ --region eu-central-1

# Expected output:
# 2026-06-01 02:15:00 123456789 mongodb_20260601_021500.tar.gz
# 2026-05-31 02:12:00 123456789 mongodb_20260531_021200.tar.gz
# ...

# Check backup size
aws s3 ls s3://algblogs-mongodb-backups/ --recursive --human-readable --summarize

# Get metadata
aws s3api head-object \
  --bucket algblogs-mongodb-backups \
  --key mongodb_20260601_021500.tar.gz
```

---

## Backup Disaster Checklist

**If production database is lost**:

1. ✅ Stop production traffic (optional, prevents new data loss)
2. ✅ Find latest backup: `aws s3 ls s3://algblogs-mongodb-backups/`
3. ✅ Download restore script: `./infrastructure/scripts/restore_mongodb.sh`
4. ✅ SSH to EC2: `aws ssm start-session --target i-prod-instance`
5. ✅ Run restore: `./restore_mongodb.sh mongodb_20260601_020000.tar.gz`
6. ✅ Verify data: `docker exec mongo mongosh algblogs --eval "db.stats()"`
7. ✅ Resume production

**Total recovery time**: ~5 minutes

---

## Backup Best Practices

✅ **DO**:

- ✅ Test restore monthly (make sure backups actually work)
- ✅ Keep 30+ days history (coverage for delayed detection)
- ✅ Encrypt backups (S3 server-side encryption)
- ✅ Version backups (S3 versioning enabled)
- ✅ Monitor backup jobs (CloudWatch logs)
- ✅ Document restore procedure (you did!)

❌ **DON'T**:

- ❌ Only keep last backup (old bugs can't be recovered)
- ❌ Store backups in same region only (region failure)
- ❌ Unencrypted backups (security risk)
- ❌ Manual backup process (forgetful)
- ❌ Never test restore (finding it broken when you need it)

---

## Cost

| Item                     | Cost             |
| ------------------------ | ---------------- |
| S3 storage (30 × 500 MB) | $0.40/month      |
| S3 API calls             | $0.10/month      |
| **Total**                | **~$0.50/month** |

Negligible cost for data safety.

---

## Summary

**What you have now**:
✅ Daily automated backups (2 AM UTC)  
✅ 30-day retention  
✅ Encrypted S3 storage  
✅ Restore script ready  
✅ GitHub Actions monitoring

**You're prepared for disaster!**

**Next**: Monitoring in `05_monitoring_health.md`
