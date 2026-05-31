# AlgBlogs — DevOps Full Report
## For LaTeX Beamer Presentation

> Last updated: 2026-05-31
> AWS cross-platform deployment → automatic "A" grade bonus (professor requirement)

---

## 0. Professor Requirements Checklist

| Requirement | Status | How |
|---|---|---|
| Web frontend + backend database | DONE | Next.js (×2) + MongoDB |
| IaC provisions full infra in one command | DONE | `terraform apply` |
| Deployment platform choice (VM/PaaS/K8s) | VM (EC2) | Justified below |
| Database solution | DONE | MongoDB in Docker + daily S3 backup |
| CI/CD pipeline on GitHub | DONE | GitHub Actions |
| Pipeline triggers on code push automatically | DONE | push to `main` → full deploy |
| Build + test + deploy in pipeline | DONE | compile, smoke test, docker build, SSM deploy |
| No manual steps after merge | DONE | zero human intervention after `git push` |
| Cloud platform = AWS (not Azure) | DONE | **+1 grade bonus** |
| Live demo: app running | READY | EC2 Elastic IP, 3 services |
| Live demo: `terraform apply` | READY | single command |
| Live demo: CI/CD in action | READY | push to main → watch GitHub Actions |

---

## 1. Application Description

**AlgBlogs** — a community blogging platform for Algerian society.

Three deployable components:

| Service | Technology | Port |
|---|---|---|
| `users_ui` | Next.js 14 (TypeScript) | 80 |
| `admin_dashboard` | Next.js 14 (TypeScript) | 3001 |
| `api` | FastAPI (Python 3.11) | 8000 |
| `mongo` | MongoDB 7 | internal |

Data engineering layer (Airflow + Databricks + S3) runs separately — the DevOps module focuses on the three application components above.

---

## 2. Architecture — Full Picture

```
┌──────────────────────────────────────────────────────────────────┐
│  DEVELOPERS (multiple)                                           │
│                                                                  │
│  Dev A: feature/auth  ──┐                                        │
│  Dev B: feature/feed  ──┼──► PR → develop branch                │
│  Dev C: hotfix/bug    ──┘         │                              │
│                                   ▼                              │
│                         PR → main branch                         │
└──────────────────────────────────┬───────────────────────────────┘
                                   │ git push (automatic trigger)
                                   ▼
┌──────────────────────────────────────────────────────────────────┐
│  GITHUB ACTIONS                                                  │
│                                                                  │
│  CI (every branch/PR)          CD (main only)                    │
│  ├── API smoke test            ├── 1. OIDC → AWS IAM Role        │
│  ├── Users UI build            ├── 2. terraform apply            │
│  └── Admin Dashboard build     ├── 3. docker build + ECR push    │
│                                │      ├── api:latest + :sha      │
│                                │      ├── users-ui:latest + :sha │
│                                │      └── admin:latest + :sha    │
│                                ├── 4. SSM → deploy.sh on EC2     │
│                                └── 5. Print live URLs            │
└──────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────┐
│  AWS (eu-central-1 / Frankfurt)                                  │
│                                                                  │
│  S3: algblogs-terraform-state  ← Terraform remote state          │
│  S3: algblogs-backups-prod     ← Daily MongoDB backups (30d)     │
│  S3: algblogs-lakehouse-prod   ← Raw event JSONL (data eng.)     │
│                                                                  │
│  ECR: algblogs-api-prod             ┐                            │
│  ECR: algblogs-users-ui-prod        ├── Docker image registry    │
│  ECR: algblogs-admin-dashboard-prod ┘  (last 30 images kept)     │
│                                                                  │
│  ┌───────────────────────────────────────────────────────────┐   │
│  │  EC2 t3.small  (Amazon Linux 2023)  — Elastic IP          │   │
│  │                                                           │   │
│  │  ┌──────────────────────────────────────────────────┐     │   │
│  │  │  Docker Compose (managed by deploy.sh)           │     │   │
│  │  │                                                  │     │   │
│  │  │  mongo:7          ← auth/users data              │     │   │
│  │  │  api:8000         ← FastAPI backend              │     │   │
│  │  │  users_ui:80      ← public website               │     │   │
│  │  │  admin_dash:3001  ← admin panel                  │     │   │
│  │  └──────────────────────────────────────────────────┘     │   │
│  │                                                           │   │
│  │  /opt/algblogs/deploy.sh     ← called via SSM            │   │
│  │  /opt/algblogs/rollback.sh   ← revert to any SHA         │   │
│  │  /opt/algblogs/backup.sh     ← cron 02:00 UTC daily      │   │
│  └───────────────────────────────────────────────────────────┘   │
│                                                                  │
│  IAM Role (EC2): SSM + ECR pull + S3 backup write               │
│  IAM Role (GitHub Actions): EC2 + ECR + S3 + IAM + SSM          │
└──────────────────────────────────────────────────────────────────┘
```

---

## 3. Infrastructure as Code — Terraform

**Location:** `infrastructure/terraform_app/`

**State backend:** S3 bucket `algblogs-terraform-state` (remote, team-safe)

**Single command to deploy everything:**
```bash
terraform init
terraform apply   # provisions all AWS resources automatically
```

### Resources provisioned by Terraform

| Resource | Name | Purpose |
|---|---|---|
| `aws_ecr_repository` × 3 | `algblogs-api-prod`<br>`algblogs-users-ui-prod`<br>`algblogs-admin-dashboard-prod` | Docker image storage |
| `aws_ecr_lifecycle_policy` × 3 | — | Auto-delete images beyond last 30 |
| `aws_s3_bucket` | `algblogs-backups-prod` | MongoDB backup storage |
| `aws_s3_bucket_lifecycle_configuration` | expire > 30 days | Auto-delete old backups |
| `aws_security_group` | `algblogs-app-sg-prod` | Open ports 80, 8000, 3001 |
| `aws_iam_role` (EC2) | `algblogs-ec2-role-prod` | EC2 permissions |
| `aws_iam_role_policy` | ecr-pull | EC2 can pull Docker images |
| `aws_iam_role_policy` | s3-backup | EC2 can write backups to S3 |
| `aws_iam_role_policy_attachment` | SSMManagedInstanceCore | EC2 accepts SSM commands |
| `aws_iam_instance_profile` | — | Attaches role to EC2 |
| `aws_instance` | `algblogs-app-prod` | EC2 `t3.small`, AL2023 |
| `aws_eip` | `algblogs-eip-prod` | Static public IP |
| `aws_eip_association` | — | Links EIP to EC2 |

**Total resources: 17** — all provisioned with `terraform apply`.

### Why EC2 (VM) instead of PaaS or Kubernetes?

| Option | Why rejected |
|---|---|
| PaaS (Elastic Beanstalk) | Less control over multi-container compose; overkill for a student project |
| Kubernetes (EKS) | Very expensive ($100+/month for managed control plane); complex for 3 services |
| **EC2 (VM)** | **Full control, cheapest option (~$15/month t3.small), Docker Compose already written, simple to demo** |

### Why MongoDB in Docker instead of RDS/DocumentDB?

- DocumentDB costs ~$200/month minimum — not feasible for a student project
- MongoDB in Docker + S3 backup gives adequate durability for this scale
- Data is protected by: Docker volume (local persistence) + daily S3 backup (disaster recovery)

---

## 4. CI Pipeline — GitHub Actions

**File:** `.github/workflows/ci.yml`

**Triggers:** Every push and every pull request (all branches)

### Jobs

#### Job 1: API smoke test
```
1. Checkout repo
2. Set up Python 3.11
3. pip install -r api/requirements.txt
4. python -m compileall api        ← syntax check
5. Start uvicorn in background
6. Poll GET /health (30 retries × 1s)
7. Run openapi_sweep_test.py       ← calls every endpoint, fails on 5xx
```

#### Job 2: Users UI build
```
1. Checkout repo
2. Set up Node 20 (npm cache enabled)
3. npm ci
4. npm run build (Next.js production build)
```

#### Job 3: Admin Dashboard build  ← NEW
```
1. Checkout repo
2. Set up Node 20 (npm cache enabled)
3. npm ci
4. npm run build (Next.js production build)
```

All three jobs run **in parallel** — total CI time ~2–3 minutes.

---

## 5. CD Pipeline — GitHub Actions

**File:** `.github/workflows/deploy_aws.yml`

**Trigger:** Push to `main` only (or manual dispatch)

**Concurrency:** Only one deploy runs at a time — if two pushes land quickly, the older one is cancelled.

### Full automated flow (zero manual steps)

```
Step 1 — OIDC Authentication
  GitHub → AWS (no stored access keys, uses web identity token)
  Assumes role: algblogs-github-actions-role

Step 2 — Terraform apply
  terraform init (downloads providers, connects to S3 state)
  terraform validate
  terraform apply -auto-approve
  → Creates/updates all 17 AWS resources

Step 3 — Read infrastructure outputs
  EC2 instance ID, public IP, ECR repo URLs

Step 4 — ECR Login
  aws-actions/amazon-ecr-login

Step 5 — Build & push API Docker image
  docker build -f api/Dockerfile .
  Tagged: :latest and :<git-sha>
  docker push to ECR

Step 6 — Build & push Users UI Docker image
  docker build -f users_ui/Dockerfile
  Build arg: NEXT_PUBLIC_API_URL=http://<EC2-IP>:8000
  Tagged: :latest and :<git-sha>

Step 7 — Build & push Admin Dashboard Docker image  ← NEW
  docker build -f admin_dashboard/Dockerfile
  Build arg: NEXT_PUBLIC_API_URL=http://<EC2-IP>:8000
  Tagged: :latest and :<git-sha>

Step 8 — Wait for SSM agent
  Polls EC2 SSM status (30 retries × 10s)

Step 9 — Remote deploy via AWS SSM
  aws ssm send-command → runs /opt/algblogs/deploy.sh on EC2
  NO SSH REQUIRED — EC2 never needs a key pair
  deploy.sh does:
    1. ECR login (uses EC2 IAM role)
    2. docker compose pull  (downloads new images)
    3. docker compose up -d --remove-orphans
    4. docker image prune -f (clean up old layers)

Step 10 — Print live URLs
  Users UI:        http://<Elastic-IP>
  API health:      http://<Elastic-IP>:8000/health
  Admin Dashboard: http://<Elastic-IP>:3001
  Git SHA deployed: <sha>
```

**Total pipeline time: ~5–7 minutes** from `git push` to live deployment.

---

## 6. Multi-Developer Workflow

**Branching strategy (GitFlow-lite):**

```
main        ──────────────────────────────► production
               ▲
develop     ───┤ PR (CI must pass + 1 review)
               ▲
feature/X   ───┤ PR (CI must pass)
hotfix/Y    ───┘
```

**Rules:**
- Every developer works on a feature branch
- PRs to `develop`: CI must pass (no code review required for small teams)
- PRs from `develop` → `main`: CI must pass + at least 1 code review approval
- Push to `main` = automatic production deploy (no one touches the server)
- No developer ever SSHes into the EC2 server

**One-time developer onboarding:**
```bash
git clone https://github.com/imadbenmadi/AlgBlogs.git
cd AlgBlogs
git checkout -b feature/my-feature
# ... make changes ...
git push origin feature/my-feature
# open PR on GitHub → CI runs automatically
```

---

## 7. Database Backup Strategy

**Problem:** MongoDB running in Docker loses data if the EC2 instance is terminated.

**Solution:** Automated daily backup to AWS S3.

**How it works:**
```
Every day at 02:00 UTC (cron on EC2):
  1. mongodump --archive --gzip  (streams from running container)
  2. aws s3 cp → s3://algblogs-backups-prod/mongodb/TIMESTAMP/algblogs.gz
  3. S3 lifecycle policy auto-deletes backups older than 30 days

Backup log: /var/log/algblogs-backup.log
```

**EC2 IAM permissions** allow the instance to write to the backup bucket — no credentials stored on disk.

**Restore procedure:**
```bash
aws s3 cp s3://algblogs-backups-prod/mongodb/TIMESTAMP/algblogs.gz /tmp/
docker exec -i $(docker compose ps -q mongo) \
  mongorestore --archive --gzip < /tmp/algblogs.gz
```

---

## 8. Security Design Choices

| Choice | What | Why |
|---|---|---|
| OIDC (no long-lived keys) | GitHub → AWS auth | Keys can leak in logs; OIDC tokens expire in 1 hour |
| IAM roles (not root) | EC2 and GitHub both use scoped roles | Least privilege — EC2 can only pull ECR + write S3 backups |
| No SSH on EC2 | SSM for all remote operations | No key pair = no key to lose; all commands are audited in CloudTrail |
| Secrets in GitHub Secrets | JWT secret, admin credentials | Never stored in code or logs |
| ECR lifecycle policy | Keep last 30 images | Control storage costs; old images auto-expire |
| S3 public access block | Backup bucket | Backups are never publicly accessible |

---

## 9. One-Time Bootstrap (before first deploy)

Before GitHub Actions can deploy, run once locally:

```bash
# Prerequisites: AWS CLI configured as admin user
chmod +x scripts/bootstrap_aws.sh
./scripts/bootstrap_aws.sh
```

This script:
1. Creates the S3 Terraform state bucket (`algblogs-terraform-state`)
2. Creates the GitHub OIDC identity provider in AWS IAM
3. Creates the IAM role (`algblogs-github-actions-role`) with the trust policy for this repo
4. Attaches required policies (EC2, ECR, S3, SSM, IAM)
5. Prints the 4 GitHub secrets you need to set

After that, every deploy is fully automatic.

---

## 10. Summary — What Was Implemented

### Pre-existing
- `api/Dockerfile` — FastAPI production container
- `users_ui/Dockerfile` — Next.js multi-stage container
- `docker-compose.local.yml` — local dev stack
- Basic CI (API + users_ui)
- Basic CD (Terraform + ECR + SSM)
- Terraform: EC2, ECR ×2, EIP, security group (ports 80+8000), IAM role

### Added / Fixed
| What | File(s) | Details |
|---|---|---|
| Admin dashboard container | `admin_dashboard/Dockerfile` | Multi-stage Node 20 build |
| Admin dashboard in CI | `.github/workflows/ci.yml` | 3rd parallel build job |
| Admin dashboard in CD | `.github/workflows/deploy_aws.yml` | Build + push + deploy |
| Admin dashboard ECR repo | `infrastructure/terraform_app/main.tf` | With lifecycle policy |
| Admin dashboard in compose | `userdata.sh.tmpl` | Port 3001 exposed |
| Port 3001 open | `main.tf` security group | Admin dashboard accessible |
| S3 backup bucket | `main.tf` | `algblogs-backups-prod`, 30-day lifecycle |
| S3 backup IAM | `main.tf` | EC2 role can write to backup bucket |
| Docker healthchecks | `userdata.sh.tmpl` | mongo → api → UIs dependency chain |
| Automated DB backup | `userdata.sh.tmpl` | `backup.sh` + cron daily 02:00 UTC |
| Rollback script | `userdata.sh.tmpl` | `rollback.sh <sha>` via SSM |
| Terraform outputs | `outputs.tf` | admin ECR URL + backup bucket name |
| One-time bootstrap | `scripts/bootstrap_aws.sh` | OIDC + state bucket + IAM role |
| Multi-developer branching | documented | feature → develop → main |

---

## 11. LaTeX Slide Outline (13 slides)

1. **Title** — AlgBlogs DevOps on AWS
2. **Application Overview** — 3 services, Algerian blogging platform
3. **Architecture Diagram** — full picture (Section 2)
4. **Why AWS** — cross-platform bonus grade, cost comparison
5. **Infrastructure as Code** — Terraform, 17 resources, single command
6. **Design Choices** — VM vs PaaS vs K8s, MongoDB vs RDS
7. **Containerisation** — 3 Dockerfiles, multi-stage builds, Docker Compose
8. **CI Pipeline** — GitHub Actions, 3 parallel jobs, smoke test
9. **CD Pipeline** — OIDC → Terraform → ECR → SSM, zero manual steps
10. **Multi-Developer Workflow** — branching strategy, PR gates
11. **Database Backup** — mongodump, S3, cron, lifecycle policy, restore
12. **Security** — OIDC, IAM least privilege, no SSH, secrets management
13. **Demo + Results** — live URLs, pipeline timing, conclusion

---

## 12. Demo Script

**For the live demo:**

```bash
# Show 1: IaC in one command
cd infrastructure/terraform_app
terraform apply   # professor watches resources appear in AWS console

# Show 2: CI/CD triggered by code change
echo "# demo change" >> README.md
git add README.md && git commit -m "demo: trigger pipeline"
git push origin main
# Open GitHub Actions tab → watch 5-step pipeline run live

# Show 3: App is live
open http://<ELASTIC_IP>           # users_ui
open http://<ELASTIC_IP>:8000/docs # API swagger
open http://<ELASTIC_IP>:3001      # admin dashboard
```
