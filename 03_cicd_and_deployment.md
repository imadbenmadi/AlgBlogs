# AlgBlogs — CI/CD, Deployment & Infrastructure Guide

## Overview

```
Developer machine (Windows + Docker Desktop)
  │
  ▼
Dev Container (Ubuntu inside Docker)
  │
  ▼  git push feature/x → PR → merge
GitHub (protected branches)
  │
  ├── merge to staging  ──►  deploy_staging.yml  ──►  Staging EC2
  │                                                     + DB refresh from prod backup
  │
  └── merge to main     ──►  deploy_prod.yml     ──►  Prod EC2
                                                       (requires prod environment approval)

Scheduled (daily 02:00 UTC):
  backup.yml  ──►  backup.sh on Prod EC2  ──►  S3 (algblogs-backups-prod)
```

---

## GitHub Actions Workflows

| File                 | Trigger                        | What it does                                           |
| -------------------- | ------------------------------ | ------------------------------------------------------ |
| `ci.yml`             | All PRs + push to main/staging | Runs API smoke test + Next.js build                    |
| `deploy_staging.yml` | Push to `staging`              | Build → ECR (:staging) → SSM deploy → DB refresh       |
| `deploy_prod.yml`    | Push to `main`                 | Build → ECR (:latest + :sha) → SSM deploy → smoke test |
| `backup.yml`         | Daily 02:00 UTC                | SSM backup command on prod EC2 → S3                    |

### Image tagging strategy

- `prod` images: `:latest` + `:<git-sha>` (e.g., `abc1234`)
- `staging` images: `:staging` + `:<git-sha>`
- Old SHA tags are kept for rollback, latest 30 cleaned up by ECR lifecycle

---

## Branch Protection Setup (do this in GitHub UI once)

1. Go to **GitHub → Repository → Settings → Branches**
2. Click **"Add rule"** for branch `main`:
    - ✅ Require a pull request before merging
    - ✅ Require approvals: **1**
    - ✅ Require status checks to pass: select `API (lint / smoke test)` and `Users UI (build)`
    - ✅ Do not allow bypassing the above settings
3. Repeat for branch `staging` with same rules

---

## First-Time AWS Setup (fresh account)

### 1. Create the S3 bucket for Terraform state (once, manually)

```bash
aws s3 mb s3://algblogs-terraform-state --region eu-central-1
aws s3api put-bucket-versioning \
  --bucket algblogs-terraform-state \
  --versioning-configuration Status=Enabled
```

### 2. Create EC2 key pair (for deployer SSH)

```bash
aws ec2 create-key-pair \
  --key-name algblogs \
  --region eu-central-1 \
  --query 'KeyMaterial' \
  --output text > ~/.ssh/algblogs.pem
chmod 600 ~/.ssh/algblogs.pem
```

### 3. Create OIDC provider for GitHub Actions

```bash
aws iam create-open-id-connect-provider \
  --url https://token.actions.githubusercontent.com \
  --client-id-list sts.amazonaws.com \
  --thumbprint-list 6938fd4d98bab03faadb97b34396831e3780aea1
```

### 4. Create IAM role for GitHub Actions

In the AWS IAM console, create a role with:

- **Trusted entity type**: Web Identity
- **Identity provider**: `token.actions.githubusercontent.com`
- **Audience**: `sts.amazonaws.com`
- **Condition**: `repo:imadbenmadi/AlgBlogs:*`
- **Policies**: `AdministratorAccess` (for Terraform)

Copy the Role ARN and add it as `AWS_ROLE_ARN` in GitHub Secrets.

### 5. Run Terraform for the first time

```bash
cd infrastructure/terraform_app
terraform init
terraform plan -var="jwt_secret=" -var="admin_email=admin@admin.com" -var="admin_password="
terraform apply
```

---

## GitHub Actions Secrets (set in GitHub → Settings → Secrets)

| Secret            | Description                                                                 |
| ----------------- | --------------------------------------------------------------------------- |
| `AWS_ROLE_ARN`    | IAM Role ARN for OIDC (from step 4 above)                                   |
| `JWT_SECRET`      | Strong random string, 64+ chars                                             |
| `ADMIN_EMAIL`     | Admin account email for prod                                                |
| `ADMIN_PASSWORD`  | Admin account password for prod                                             |
| `PROD_API_URL`    | Production API URL (e.g., `https://api.algblogs.com` or `http://<ip>:8000`) |
| `STAGING_API_URL` | Staging API URL (e.g., `http://<staging-ip>:8000`)                          |

---

## Manual Deployment (Deployer Server)

```bash
# SSH into the deployer EC2
ssh -i ~/.ssh/algblogs.pem ec2-user@18.199.32.158

# Enter the project
cd ~/projects/AlgBlogs

# Pull latest code
git pull

# Deploy to staging
./infrastructure/scripts/deploy.sh staging

# Deploy to production (will prompt for confirmation implicitly via workflow)
./infrastructure/scripts/deploy.sh prod
```
terraform_app $ ssh -i ~/.ssh/algblogs.pem ec2-user@18.199.32.158
The authenticity of host '18.199.32.158 (18.199.32.158)' can't be established.
ED25519 key fingerprint is SHA256:eyzQ5UEtX3G8m1PITt+OSojczfJI6ZFzqCpRarrE57o.
This key is not known by any other names
Are you sure you want to continue connecting (yes/no/[fingerprint])? yes
Warning: Permanently added '18.199.32.158' (ED25519) to the list of known hosts.
   ,     #_
   ~\_  ####_
  ~~  \_#####\
  ~~     \###|
  ~~       \#/ ___   Amazon Linux 2023 (ECS Optimized)
   ~~       V~' '->
    ~~~         /
      ~~._.   _/
         _/ _/
       _/m/'

For documentation, visit http://aws.amazon.com/documentation/ecs
[ec2-user@ip-172-31-10-15 ~]$ 
---

## Rollback

```bash
# SSH into prod EC2 via SSM (no SSH key needed for SSM)
aws ssm start-session --target <prod-instance-id> --region eu-central-1

# On the EC2
sudo /opt/algblogs/rollback.sh <git-sha>
# Example: sudo /opt/algblogs/rollback.sh abc1234
```

The rollback.sh swaps the `:latest` image tag for the given SHA tag and restarts services.

---

## Backup & Restore

### Trigger a manual backup

```bash
# From GitHub Actions UI: go to Actions → Daily MongoDB Backup → Run workflow
# Or from SSM:
aws ssm send-command \
  --region eu-central-1 \
  --instance-ids <prod-instance-id> \
  --document-name "AWS-RunShellScript" \
  --parameters '{"commands":["/opt/algblogs/backup.sh"]}'
```

### List available backups

```bash
aws s3 ls s3://algblogs-backups-prod/mongodb/ --region eu-central-1 --recursive | sort
```

### Restore prod from backup (disaster recovery)

```bash
# SSH into prod EC2 via SSM
aws ssm start-session --target <prod-instance-id> --region eu-central-1

# On the EC2 (will ask for confirmation)
/opt/algblogs/restore.sh prod mongodb/20260601_020000/algblogs.gz
```

### Restore staging from prod backup

Happens automatically on every staging deploy via `deploy_staging.yml`.  
To trigger manually:

```bash
aws ssm send-command \
  --instance-ids <staging-instance-id> \
  --document-name "AWS-RunShellScript" \
  --parameters '{"commands":["/opt/algblogs/restore.sh staging mongodb/20260601_020000/algblogs.gz"]}'
```

---

## Monitoring

### CloudWatch Dashboard

```
https://eu-central-1.console.aws.amazon.com/cloudwatch/home?region=eu-central-1#dashboards:name=algblogs-overview
```

Shows: Prod CPU, Staging CPU, Network In/Out.

### Alarms

| Alarm                        | Threshold           | Action        |
| ---------------------------- | ------------------- | ------------- |
| `algblogs-prod-cpu-high`     | CPU > 80% for 4 min | Email via SNS |
| `algblogs-prod-status-check` | StatusCheckFailed   | Email via SNS |
| `algblogs-staging-cpu-high`  | CPU > 85%           | Email via SNS |

Alerts go to `imadbenmadi@gmail.com` (configured in `cloudwatch.tf → var.alert_email`).

### View logs on EC2

```bash
# Via SSM session on prod
aws ssm start-session --target <instance-id> --region eu-central-1

# On the EC2
docker compose -f /opt/algblogs/docker-compose.yml logs -f api
docker compose -f /opt/algblogs/docker-compose.yml logs -f users_ui
tail -f /var/log/algblogs-backup.log
```

---

## Terraform Cheat Sheet

```bash
cd infrastructure/terraform_app

# See what will change
terraform plan

# Apply changes
terraform apply

# Get resource IDs and IPs
terraform output

# Destroy everything (CAREFUL — this deletes prod)
# terraform destroy
```

Key outputs:

- `app_public_ip` — prod EC2 IP
- `staging_public_ip` — staging EC2 IP
- `deployer_public_ip` — deployer EC2 IP (SSH target)
- `cloudwatch_dashboard_url` — dashboard link
