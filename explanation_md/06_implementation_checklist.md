# Implementation Checklist & Roadmap

**From**: 60% to 100% DevOps complete  
**Effort**: ~25 hours  
**Timeline**: 2-3 weeks

---

## Phase 1: Staging Environment (Week 1)

**Goal**: Create develop branch → staging EC2 for safe testing

### Task 1.1: Create Staging EC2 in Terraform

- [ ] Edit `infrastructure/terraform_app/main.tf`
    - Add second EC2 instance (staging)
    - Use same configuration as prod (t3.small, etc.)
    - Tag as "staging"

- [ ] Create `infrastructure/terraform_app/outputs.tf` update
    - Output both prod and staging instance IDs
    - Output both Elastic IPs

- [ ] Deploy:

```bash
cd infrastructure/terraform_app
terraform apply
# Watch for 2 EC2 instances being created
```

**Files to create/modify**:

```
infrastructure/terraform_app/main.tf          (add staging EC2)
infrastructure/terraform_app/outputs.tf       (add staging outputs)
```

**Verification**: AWS Console → EC2 → should see 2 instances

---

### Task 1.2: Update CI/CD for Staging Deployment

- [ ] Create `.github/workflows/deploy_staging.yml` (NEW)
    - Trigger: merge to `develop` branch
    - Steps:
        1. Build Docker images
        2. Push to ECR
        3. Get staging instance ID from Terraform
        4. SSH via SSM
        5. `docker compose pull && docker compose up -d`

- [ ] Create `.github/workflows/deploy_prod.yml` (NEW)
    - Trigger: merge to `main` branch
    - Same steps as staging, but different instance
    - Add: manual approval gate (optional but recommended)

- [ ] Update `.github/workflows/ci.yml` (existing)
    - No changes needed, runs on every PR/push

**Files to create**:

```
.github/workflows/deploy_staging.yml          (NEW)
.github/workflows/deploy_prod.yml             (NEW)
```

**Verification**:

- Push to develop branch
- Watch GitHub Actions
- Should deploy to staging EC2 (not prod)

---

### Task 1.3: Create develop Branch

- [ ] On GitHub:
    - Create new branch `develop` from `main`
    - Set default branch to `develop` (optional, safer if you keep main)
    - Or keep main as prod, use develop for staging

- [ ] Enable branch protection on `develop`:
    - Require 1 PR review
    - Require CI to pass
    - Auto-dismiss stale reviews

- [ ] Enable branch protection on `main`:
    - Require 2 PR reviews
    - Require CI to pass
    - Include admins in restrictions

**Files to create/modify**: None (GitHub UI)

**Verification**:

- Try to push directly to main/develop → should be blocked
- Only PRs allowed

---

### Task 1.4: Document Multi-Dev Workflow

- [ ] Create `docs/DEVELOPMENT_WORKFLOW.md`
    - Copy content from `explanation_md/02_multi_dev_workflow.md`
    - Customize for your team

**Files to create**:

```
docs/DEVELOPMENT_WORKFLOW.md                  (NEW)
```

---

## Phase 2: Backups & Monitoring (Week 2)

**Goal**: Data safety + operational visibility

### Task 2.1: Create S3 Backup Bucket

- [ ] Edit `infrastructure/terraform_app/s3.tf` (NEW)
    - Create S3 bucket for backups
    - Enable versioning
    - Enable encryption
    - Block public access

- [ ] Update EC2 IAM role
    - Allow S3 PutObject, GetObject, DeleteObject

- [ ] Deploy:

```bash
terraform apply
# S3 bucket should be created
```

**Files to create**:

```
infrastructure/terraform_app/s3.tf            (NEW)
```

**Verification**: AWS Console → S3 → should see `algblogs-mongodb-backups-*`

---

### Task 2.2: Create Backup Scripts

- [ ] Create `infrastructure/scripts/backup_mongodb.sh` (NEW)
    - Dump MongoDB
    - Compress to tar.gz
    - Upload to S3
    - Delete old backups (>30 days)

- [ ] Create `infrastructure/scripts/restore_mongodb.sh` (NEW)
    - Download from S3
    - Extract
    - Drop existing DB
    - Restore from dump

- [ ] Make executable:

```bash
chmod +x infrastructure/scripts/backup_mongodb.sh
chmod +x infrastructure/scripts/restore_mongodb.sh
```

**Files to create**:

```
infrastructure/scripts/backup_mongodb.sh      (NEW)
infrastructure/scripts/restore_mongodb.sh     (NEW)
```

**Verification**:

```bash
# Test locally (if you have mongo)
./infrastructure/scripts/backup_mongodb.sh
aws s3 ls s3://algblogs-mongodb-backups/
# Should see backup file
```

---

### Task 2.3: Setup Automated Backups

- [ ] SSH to EC2:

```bash
aws ssm start-session --target i-prod-instance
```

- [ ] On EC2:
    - Copy backup script to `/opt/algblogs/`
    - Add cron job:
        ```bash
        sudo crontab -e
        # Add: 0 2 * * * /opt/algblogs/backup_mongodb.sh
        ```

- [ ] Create GitHub Actions backup workflow
    - `.github/workflows/backup.yml` (NEW)
    - Trigger: daily at 2 AM UTC
    - Manual dispatch for testing

**Files to create**:

```
.github/workflows/backup.yml                  (NEW)
```

**Verification**:

- Wait 24 hours OR manually trigger workflow
- Check S3: `aws s3 ls s3://algblogs-mongodb-backups/`

---

### Task 2.4: CloudWatch Monitoring

- [ ] Create `infrastructure/terraform_app/monitoring.tf` (NEW)
    - SNS topic for alerts
    - CloudWatch alarms (CPU, memory, disk, API)
    - Email subscription

- [ ] Create `infrastructure/terraform_app/dashboard.tf` (NEW)
    - CloudWatch dashboard
    - Metrics visualization

- [ ] Deploy:

```bash
terraform apply -var="alert_email=your@email.com"
# Confirm SNS subscription email
```

- [ ] Install CloudWatch Logs agent on EC2:
    - Via userdata or manual SSH
    - See `05_monitoring_health.md` for script

**Files to create**:

```
infrastructure/terraform_app/monitoring.tf    (NEW)
infrastructure/terraform_app/dashboard.tf     (NEW)
```

**Verification**:

- CloudWatch → Dashboards → should see metrics
- SNS → check email subscriptions

---

### Task 2.5: Docker Healthchecks

- [ ] Update `docker-compose.yml` (existing)
    - Add healthcheck blocks to api, users_ui, admin_dashboard, mongo
    - See `05_monitoring_health.md` for example

- [ ] Test locally:

```bash
docker compose up --build
docker compose ps
# Should show "healthy" for all services

# Force container to crash:
docker exec $(docker ps -q -f "name=api") kill 1
sleep 30
docker compose ps
# Should auto-restart, show "healthy" again
```

**Files to modify**:

```
docker-compose.yml                            (update: add healthchecks)
```

---

## Phase 3: Domain & HTTPS (Week 3)

**Goal**: Professional deployment on real domain

### Task 3.1: Register Domain

- [ ] AWS Console → Route 53 → Register domain
    - Search: `algblogs.com` (or your choice)
    - Price: ~$12/year
    - Purchase

- [ ] Wait for registration to complete
    - Usually instant, sometimes 24 hours

**Files to create/modify**: None

**Verification**: AWS Console → Route 53 → Registered domains

---

### Task 3.2: Update Terraform for Domain

- [ ] Update `infrastructure/terraform_app/variables.tf` (existing)
    - Add: `domain_name` variable

- [ ] Create `infrastructure/terraform_app/route53.tf` (NEW)
    - Route 53 records (A, www, api subdomains)
    - Point to Elastic IP

- [ ] Deploy:

```bash
terraform apply -var="domain_name=algblogs.com"
```

- [ ] Wait for DNS propagation (5-30 minutes)

```bash
nslookup algblogs.com
# Should return your Elastic IP
```

**Files to create/modify**:

```
infrastructure/terraform_app/variables.tf     (add domain_name)
infrastructure/terraform_app/route53.tf       (NEW)
```

**Verification**:

```bash
nslookup algblogs.com
dig algblogs.com +short
# Both should show your Elastic IP
```

---

### Task 3.3: Add HTTPS/TLS

**Option A: nginx + Let's Encrypt** (recommended)

- [ ] Create `infrastructure/scripts/nginx.conf` (NEW)
    - Reverse proxy config
    - HTTP → HTTPS redirect

- [ ] Update EC2 userdata to install nginx:
    - Certbot setup
    - Cron for auto-renewal

- [ ] Update `docker-compose.yml`
    - Add nginx service
    - Mount nginx config
    - Mount SSL certificates

- [ ] Deploy and test:

```bash
# After EC2 boots:
curl -I https://algblogs.com
# Should get: 200 OK with valid cert
```

**Files to create/modify**:

```
infrastructure/scripts/nginx.conf             (NEW)
docker-compose.yml                            (add nginx service)
```

**Option B: AWS ALB + ACM** (more professional)

- [ ] Create `infrastructure/terraform_app/alb.tf` (NEW)
    - Application Load Balancer
    - ACM certificate
    - Listener: 443 → API + UI

- [ ] Terraform creates everything automatically

**Files to create**:

```
infrastructure/terraform_app/alb.tf           (NEW)
```

---

### Task 3.4: Update CI/CD Outputs

- [ ] Update `.github/workflows/deploy_aws.yml` (existing)
    - Output URLs at end:
        - `https://algblogs.com`
        - `https://algblogs.com:8000/docs`

**Files to modify**:

```
.github/workflows/deploy_aws.yml              (update: add URL outputs)
```

---

### Task 3.5: Update Frontend API URL

- [ ] Update `users_ui/Dockerfile` (existing)
    - Build arg: `NEXT_PUBLIC_API_URL=https://api.algblogs.com`

- [ ] Or in CI: update build command with API URL

**Files to modify**:

```
users_ui/Dockerfile                           (update: API URL)
```

---

## Phase 4: Admin Dashboard Deployment (Week 2)

**Can do in parallel with Phase 2**

### Task 4.1: Containerize Admin Dashboard

- [ ] Create `admin_dashboard/Dockerfile` (NEW)
    - Similar to users_ui
    - Next.js build
    - Port 3001

```dockerfile
FROM node:20-alpine

WORKDIR /app
COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

EXPOSE 3001
CMD ["npm", "start"]
```

**Files to create**:

```
admin_dashboard/Dockerfile                    (NEW)
```

---

### Task 4.2: Add to Docker Compose

- [ ] Update `docker-compose.yml` (existing)
    - Add admin_dashboard service
    - Same pattern as users_ui
    - Port 3001
    - Healthcheck

**Files to modify**:

```
docker-compose.yml                            (add admin_dashboard service)
```

---

### Task 4.3: Update CI/CD Pipeline

- [ ] Update `.github/workflows/ci.yml` (existing)
    - Build admin_dashboard step

- [ ] Update `.github/workflows/deploy_staging.yml` (existing)
    - Build + push admin_dashboard image

- [ ] Update `.github/workflows/deploy_prod.yml` (existing)
    - Build + push admin_dashboard image

**Files to modify**:

```
.github/workflows/ci.yml                      (add admin build)
.github/workflows/deploy_staging.yml          (add admin push)
.github/workflows/deploy_prod.yml             (add admin push)
```

**Verification**:

- Push code
- Watch GitHub Actions
- Admin dashboard should build and deploy

---

## Phase 5: Documentation & Polish (Week 4)

### Task 5.1: Create Implementation Documentation

- [ ] Create `docs/DEVOPS_IMPLEMENTATION.md`
    - What was done
    - Why each decision
    - Architecture diagram

- [ ] Create `docs/DEPLOYMENT_RUNBOOK.md`
    - Step-by-step deploy instructions
    - Emergency procedures
    - Rollback guide

- [ ] Create `docs/INFRASTRUCTURE_DESIGN.md`
    - IaC decisions
    - Justification
    - Trade-offs

**Files to create**:

```
docs/DEVOPS_IMPLEMENTATION.md                 (NEW)
docs/DEPLOYMENT_RUNBOOK.md                    (NEW)
docs/INFRASTRUCTURE_DESIGN.md                 (NEW)
```

---

### Task 5.2: Update Main README

- [ ] Update root `README.md` (existing)
    - Add DevOps section
    - Link to deployment docs
    - Quick reference

---

### Task 5.3: Create Presentation

- [ ] Create LaTeX presentation (or Markdown slides)
    - Title: "AlgBlogs: Cloud-Native DevOps Solution"
    - Sections:
        1. Architecture overview
        2. IaC (Terraform)
        3. CI/CD (GitHub Actions)
        4. Staging environment
        5. Database backups
        6. Monitoring
        7. Live demo

- [ ] Record demo video (optional):
    - Show code push
    - Show GitHub Actions
    - Show app deploying
    - Show live domain

**Files to create**:

```
presentation/algblogs-devops-presentation.tex (NEW)
presentation/demo.md                          (NEW)
```

---

### Task 5.4: Testing & Validation

- [ ] [ ] Test complete flow:
    - Create feature branch
    - Make code change
    - Push to feature branch
    - Create PR to develop
    - Verify CI passes
    - Merge to develop
    - Verify staging deploy works
    - Test in staging
    - Create PR to main
    - Merge to main
    - Verify prod deploy works
    - Test prod domain

- [ ] Test backup/restore:
    - Trigger backup manually
    - Check S3
    - Restore to staging
    - Verify data integrity

- [ ] Test monitoring:
    - Force container to crash
    - Verify auto-restart
    - Check CloudWatch
    - Verify SNS email received

---

## Implementation Order (Recommended)

```
Week 1:
  Day 1-2: Staging EC2 + deploy_staging.yml
  Day 3-5: Docker healthchecks + S3 bucket + backup scripts

Week 2:
  Day 6-8: CloudWatch monitoring + Admin dashboard Dockerfile
  Day 9-10: Cron backup setup + test restore

Week 3:
  Day 11-12: Domain registration + Terraform route53
  Day 13-15: HTTPS setup (nginx or ALB)

Week 4:
  Day 16-18: Documentation + presentation
  Day 19-21: Testing + validation + fixes
```

---

## Final Checklist

Before presentation:

- [ ] All tests passing in GitHub Actions
- [ ] Staging environment working
- [ ] Production environment working
- [ ] Domain resolves correctly
- [ ] HTTPS working (green lock)
- [ ] API docs accessible
- [ ] Users UI loads
- [ ] Admin dashboard loads
- [ ] Code push auto-deploys within 5 minutes
- [ ] Backup script runs daily
- [ ] CloudWatch alarms configured
- [ ] SNS email notifications working
- [ ] Documentation complete
- [ ] Presentation ready
- [ ] Demo script practiced

---

## What You'll Have at End

✅ Professional multi-dev workflow  
✅ Staging & production environments  
✅ Automated backups to S3  
✅ CloudWatch monitoring + alerts  
✅ Real domain with HTTPS  
✅ Complete CI/CD pipeline  
✅ Auto-healing containers  
✅ Production-grade infrastructure

**Grade expectation**: A+ (100% complete DevOps)
