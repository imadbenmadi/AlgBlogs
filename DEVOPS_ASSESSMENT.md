# AlgBlogs DevOps Assessment & Gap Analysis

**Project**: AlgBlogs (Algerian blogging platform)  
**Status**: Partially complete DevOps implementation  
**Date**: June 1, 2026

---

## 1. WHAT EXISTS (Current State)

### ✅ Cloud Infrastructure (IaC)

- **Tool**: Terraform 1.7.5
- **Location**: `infrastructure/terraform_app/`
- **Provisioned Resources**:
    - EC2 instance (`t3.small`, Amazon Linux 2023)
    - Elastic IP for stable public access
    - ECR repositories (`algblogs-api-prod`, `algblogs-users-ui-prod`)
    - Security Group (ports 80, 8000 open)
    - IAM Role for EC2 (SSM + ECR access)
- **State Backend**: S3 bucket (`algblogs-terraform-state`)
- **Region**: `eu-central-1` (Frankfurt)
- **Database**: MongoDB 7 running in Docker on EC2 (not backed up, not managed by IaC)

### ✅ CI/CD Pipeline (GitHub Actions)

- **CI Workflow**: `.github/workflows/ci.yml`
    - Builds API (Python 3.11, compileall check, smoke test via OpenAPI)
    - Builds Users UI (Node 20, npm build)
    - Runs on PR + push to main
- **CD Workflow**: `.github/workflows/deploy_aws.yml`
    - OIDC authentication to AWS
    - Terraform apply (provisions infrastructure)
    - Docker builds + ECR push (API + Users UI)
    - SSM command execution on EC2 to restart containers
    - **Triggers**: push to `main` (production deploy)

### ✅ Containerization

- `api/Dockerfile` - FastAPI on port 8000
- `users_ui/Dockerfile` - Next.js on port 3000
- `docker-compose.local.yml` - Full local stack for dev

### ✅ Deployment Script

- `/opt/algblogs/deploy.sh` (embedded in EC2 userdata)
- Pulls latest images from ECR, runs `docker compose up -d`

---

## 2. CRITICAL GAPS (What's Missing for Professional DevOps)

### ❌ Multi-Developer Workflow

- **Problem**: All devs push to `main` → instant prod deploy (no staging)
- **Missing**: Feature branches → PR → review → staging → prod
- **Impact**: Risky, no way to test before production

### ❌ Database Backup Strategy

- **Problem**: MongoDB data only exists on EC2 instance (single point of failure)
- **Missing**: Automated backups to S3
- **Missing**: Restore procedure & testing
- **Impact**: Data loss if EC2 fails

### ❌ Admin Dashboard Deployment

- **Problem**: `admin_dashboard/` exists but NOT in Docker or CD pipeline
- **Missing**: Dockerfile, port assignment, ECR push
- **Missing**: URL exposure in deployment
- **Impact**: Admin features unreachable in production

### ❌ Secrets Management

- **Problem**: Secrets stored in GitHub Secrets (better than hardcoded, but not production-grade)
- **Missing**: AWS Secrets Manager integration
- **Missing**: Automatic secret rotation
- **Impact**: Compromised secrets are static

### ❌ Health Checks & Auto-Recovery

- **Problem**: Docker containers fail silently, no restart
- **Missing**: healthcheck blocks in docker-compose
- **Missing**: CloudWatch alarms & SNS notifications
- **Impact**: App down, nobody knows

### ❌ HTTPS/TLS

- **Problem**: App runs on plain HTTP (security risk)
- **Missing**: SSL/TLS termination (ACM certificate, ALB, or nginx proxy)
- **Impact**: No encryption in transit

### ❌ Rollback & Versioning

- **Problem**: Deploy always pulls `latest` image tag
- **Missing**: Versioned Docker tags (semantic versioning)
- **Missing**: Rollback script/procedure
- **Impact**: Can't recover from bad deploy

### ❌ Monitoring & Logging

- **Problem**: No centralized logs, no performance metrics
- **Missing**: CloudWatch Logs agent on EC2
- **Missing**: Application Performance Monitoring (APM)
- **Missing**: Error rate/latency dashboards
- **Impact**: Can't troubleshoot issues

### ❌ Infrastructure Tests

- **Problem**: No validation that IaC produces correct resources
- **Missing**: Terraform validation, tflint
- **Missing**: Infrastructure tests (e.g., check if security group allows right ports)
- **Impact**: Misconfigured infrastructure goes undetected

---

## 3. WHAT THE PROFESSOR EXPECTS (Mapping to Task Requirements)

| Requirement               | Status            | Current Solution         | Gap                             |
| ------------------------- | ----------------- | ------------------------ | ------------------------------- |
| **IaC in single command** | ✅ Partial        | `terraform apply` works  | ✅ Works as-is                  |
| **Choice of deployment**  | ✅ VM             | EC2 + Docker             | ✅ Justified choice             |
| **Database solution**     | ✅ DBaaS-adjacent | MongoDB on EC2           | ⚠️ Should be RDS for production |
| **CI/CD auto-trigger**    | ✅ Yes            | GitHub Actions on push   | ✅ Works                        |
| **Build step**            | ✅ Yes            | Docker builds in Actions | ✅ Works                        |
| **Test step**             | ✅ Partial        | OpenAPI sweep test only  | ⚠️ Minimal testing              |
| **Deploy step**           | ✅ Yes            | SSM + docker compose     | ✅ Works                        |
| **Staging env**           | ❌ No             | N/A                      | 🔴 MISSING                      |
| **Multi-dev workflow**    | ❌ No             | N/A                      | 🔴 MISSING                      |
| **Documentation**         | ✅ Partial        | explaanation.md + docs/  | ⚠️ Needs DevOps-specific doc    |

---

## 4. RECOMMENDED FIXES (Priority Order)

### 🔴 MUST HAVE (for passing)

1. **Staging environment** — separate GitHub branch/environment for testing
2. **Admin dashboard deployment** — add to Docker + CD pipeline
3. **Multi-dev workflow docs** — explain branching strategy, PR process
4. **DevOps implementation document** — detailed explanation of choices

### 🟡 SHOULD HAVE (for high marks)

5. **Database backup to S3** — automated MongoDB backups + restore script
6. **Health checks** — Docker healthcheck + CloudWatch alarms
7. **HTTPS/TLS** — ACM cert + ALB or nginx SSL proxy
8. **Versioned deployments** — semantic versioning for Docker images
9. **CloudWatch monitoring** — logs, metrics, dashboards

### 🟢 NICE TO HAVE (bonus points)

10. Helm/Kubernetes alternative (cross-cloud mention for bonus)
11. Canary/blue-green deployment strategy
12. Infrastructure tests (tflint, terraform validate)

---

## 5. DOMAIN & COST ASSESSMENT

### Real Domain on AWS

**Option 1: Route 53 + Elastic IP (Current Setup)**

- **Domain purchase**: Godaddy/Route53 (~$12/year for `.com`)
- **Elastic IP**: Free (currently used)
- **Hosting**: EC2 `t3.small` (~$10/month in Frankfurt)
- **ECR**: ~$0.10 per GB stored (two repos, minimal size)
- **Total**: ~$120/year + $120/year EC2 = ~$240/year

**Option 2: CloudFront + S3 (Static assets only)**

- Cheaper for static content, but API needs compute

### Total AWS Cost (Minimal)

- **Monthly**: ~$10 EC2 + $1 misc = **~$11/month** (very cheap)
- **Yearly**: **~$150** (practically free)

### Recommendation

✅ **YES, deploy with real domain** — it costs almost nothing and the professor will be impressed.

---

## 6. NEXT STEPS

### Phase 1: Fix Immediate Gaps (This Week)

- [ ] Document current architecture & justify choices
- [ ] Add admin_dashboard to Docker + CD pipeline
- [ ] Implement staging branch + environment
- [ ] Write PR/branching strategy docs

### Phase 2: Production Hardening (Next Week)

- [ ] Add S3 MongoDB backups + restore script
- [ ] Add health checks to docker-compose
- [ ] Set up CloudWatch monitoring
- [ ] Configure HTTPS/TLS (ACM + ALB or nginx)

### Phase 3: Polish & Presentation

- [ ] Write final DevOps implementation document
- [ ] Create deployment runbook for multi-dev team
- [ ] Record demo (IaC provision + deploy)
- [ ] Prepare LaTeX presentation

---

## 7. FILES TO CREATE/UPDATE

```
AlgBlogs/
├── DEVOPS_IMPLEMENTATION.md          ← Main DevOps doc (you will write)
├── DEVOPS_BRANCHING_STRATEGY.md      ← Multi-dev workflow
├── DEVOPS_DEPLOYMENT_RUNBOOK.md      ← Step-by-step for team
├── infrastructure/
│   ├── terraform_app/
│   │   ├── outputs.tf                ← Add domain output
│   │   ├── monitoring.tf             ← NEW: CloudWatch + alarms
│   │   ├── rds.tf                    ← NEW: (optional) RDS for Mongo → managed DB
│   │   └── variables.tf              ← Update with cost tags
│   └── scripts/
│       ├── backup_mongodb.sh         ← NEW: S3 backup script
│       └── restore_mongodb.sh        ← NEW: Restore procedure
├── admin_dashboard/
│   └── Dockerfile                    ← NEW
├── .github/workflows/
│   ├── ci.yml                        ← Update: add unit tests
│   ├── deploy_aws.yml                ← Update: versioning, staging, health checks
│   └── backup.yml                    ← NEW: Scheduled S3 backups
└── docs/
    └── DEVOPS_ARCHITECTURE.md        ← Architecture diagram + decisions
```

---

## Summary

**Current state**: 60% complete (IaC + basic CI/CD works)  
**To pass**: +30% (staging, admin dashboard, documentation)  
**To get A+**: +10% (monitoring, backup, HTTPS, versioning)  
**Effort**: ~40 hours remaining  
**Cost**: ~$11/month AWS (~$150/year) + free domain if using Route 53

You have the foundation. Now solidify it for professional DevOps.
