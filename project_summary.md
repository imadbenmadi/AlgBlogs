# AlgBlogs — Project Summary

> Token-saving reference. Read this at the start of each session instead of crawling the codebase.

---

## What the project is

AlgBlogs is a **Algerian community blogging platform** built as a university project spanning two modules:
- **Data Engineering** — full data lakehouse pipeline (ingestion → staging → enrichment → curation → dashboards)
- **DevOps** — CI/CD pipeline, containerisation, infrastructure-as-code, cloud deployment on AWS

---

## Repository Structure

```
AlgBlogs/
├── api/                      # Python FastAPI backend
├── users_ui/                 # Next.js 14 user-facing frontend (port 3000)
├── admin_dashboard/          # Next.js 14 admin dashboard (port 3001)
├── infrastructure/
│   ├── terraform_app/        # Terraform for EC2 + ECR + EIP (the app infra)
│   ├── terraform/            # Terraform for data infra (Databricks, S3, etc.)
│   ├── airflow/              # Airflow docker-compose + Dockerfile for pipeline orchestration
│   └── databricks/           # Databricks job configs, cluster init scripts
├── pipelines/
│   ├── raw_to_staged/        # PySpark/Python ETL: posts_clean, comments_clean, engagement_clean, etc.
│   ├── enrichment/           # NLP enrichment: emotion scoring, moderation flags
│   ├── curated/              # Mart builds: feed ranking, trends, community health, moderation
│   └── utils/                # Shared helpers
├── schemas/
│   ├── raw/                  # Raw schema definitions
│   ├── staged/               # Staged schema definitions (e.g. posts_clean_schema.py with ALGERIA_WILAYAS)
│   ├── enriched/             # Enriched schema definitions
│   └── curated/              # Curated schema definitions
├── data_quality/             # Great Expectations suites (posts, engagement, topic trends)
├── local_seed/               # Local JSONL data for dev without Databricks
├── scripts/                  # Helper scripts
├── logs/                     # Run logs
├── docs/                     # Documentation
├── docker-compose.local.yml  # Full local stack (mongo + api + users_ui)
├── run_all.ps1               # PowerShell: start all services locally
├── run_prod.ps1              # PowerShell: prod-like local run
├── stop_all.ps1              # PowerShell: stop all services
└── .github/workflows/
    ├── ci.yml                # CI: lint + smoke test API + build Users UI
    ├── deploy_aws.yml        # CD: Terraform apply + ECR push + SSM deploy to EC2
    └── amplify.yml           # AWS Amplify deploy (legacy/alternative frontend hosting)
```

---

## Tech Stack

### Backend — `api/`
- **Language**: Python 3.11
- **Framework**: FastAPI 0.104 + Uvicorn
- **Auth**: JWT (python-jose) + passlib (pbkdf2_sha256)
- **Primary DB (auth/users)**: SQLite (dev) or **MongoDB 7** (prod via `ALGBLOGS_AUTH_STORE=mongo`)
- **Data read backend**: local JSONL seed files (dev) or **Databricks SQL** (prod via `ALGBLOGS_DATA_BACKEND=databricks`)
- **Object storage**: **AWS S3** (`algblogs-lakehouse-prod`) for raw event JSONL
- **Key env vars**: `ALGBLOGS_ENV`, `JWT_SECRET`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ALGBLOGS_AUTH_STORE`, `ALGBLOGS_MONGO_URI`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`
- **Notable features**: analytics events, experiment bucketing (A/B), automod rules, post moderation, admin dashboard APIs, pipeline run tracking, S3 raw JSONL ingestion

### Frontends
| App | Port | Framework | Key deps |
|---|---|---|---|
| `users_ui` | 3000 | Next.js 14 / TypeScript | React Query, Zustand, TipTap, Zod, Tailwind |
| `admin_dashboard` | 3001 | Next.js 14 / TypeScript | Recharts, React Hook Form, Tailwind |

### Data Engineering Stack
- **Orchestration**: Apache Airflow (Docker-based, `infrastructure/airflow/`)
- **Processing**: PySpark on Databricks (serverless + cluster modes)
- **Storage**: AWS S3 lakehouse with layers: `raw/` → `staged/` → `enriched/` → `curated/`
- **Data Quality**: Great Expectations (3 suites: posts, engagement, topic trends)
- **Pipelines**: posts_clean, comments_clean, engagement_clean, analytics events, NLP emotion scoring, feed ranking, trend detection, community health, moderation marts

### Infrastructure (IaC)
- **Tool**: Terraform 1.7.5 (HashiCorp AWS provider ~5.0)
- **State backend**: S3 bucket `algblogs-terraform-state` (key: `app/terraform.tfstate`, region: `eu-central-1`)
- **AWS resources provisioned**:
  - EC2 `t3.small` (Amazon Linux 2023) with Elastic IP
  - Two ECR repositories: `algblogs-api-prod`, `algblogs-users-ui-prod`
  - Security Group: ports 80 (UI) + 8000 (API) open
  - IAM Role for EC2: SSM access + ECR pull
- **Region**: `eu-central-1` (Frankfurt)

### Containerisation
- `api/Dockerfile`: Python slim, copies `api/`, `schemas/`, `local_seed/`, runs uvicorn on 8000
- `users_ui/Dockerfile`: Multi-stage Node 20 Alpine, `NEXT_PUBLIC_API_URL` build arg, runs on 3000
- `docker-compose.local.yml`: Full local stack — mongo + api + users_ui
- Production `docker-compose.yml` is **embedded in the EC2 user-data template** (`infrastructure/terraform_app/userdata.sh.tmpl`) and re-used by `/opt/algblogs/deploy.sh` on the server

---

## CI/CD Pipelines (GitHub Actions)

### CI — `.github/workflows/ci.yml`
Triggers: push to `main`/`develop`, any PR
1. **API job**: Python 3.11, install deps, compile check, start uvicorn, wait for `/health`, run OpenAPI sweep test
2. **Users UI job**: Node 20, `npm ci`, `npm run build`

### CD — `.github/workflows/deploy_aws.yml`
Triggers: push to `main`, manual dispatch
1. OIDC → assume AWS role (`secrets.AWS_ROLE_ARN`)
2. `terraform init` + `terraform apply` in `infrastructure/terraform_app/`
3. Read outputs: `instance_id`, `public_ip`, `api_repo`, `ui_repo`
4. ECR login → build + push API Docker image (tagged `latest` + `$SHA`)
5. Build + push Users UI Docker image (with `NEXT_PUBLIC_API_URL=http://$PUBLIC_IP:8000`)
6. Wait for SSM agent on EC2 instance
7. SSM `AWS-RunShellScript` → `sudo /opt/algblogs/deploy.sh` on the EC2 instance
8. `deploy.sh` does: ECR login → `docker compose pull` → `docker compose up -d`

---

## Key GitHub Secrets Required
| Secret | Purpose |
|---|---|
| `AWS_ROLE_ARN` | OIDC role for GitHub Actions → AWS |
| `JWT_SECRET` | API JWT signing key |
| `ADMIN_EMAIL` | Admin login email |
| `ADMIN_PASSWORD` | Admin login password |

---

## Local Development

```bash
# Full local stack (MongoDB + API + Users UI)
docker compose -f docker-compose.local.yml up --build

# Or individual services
cd api && pip install -r requirements.txt
uvicorn main:app --reload --port 8000

cd users_ui && npm ci && npm run dev      # port 3000
cd admin_dashboard && npm ci && npm run dev  # port 3001
```

---

## What is NOT yet done (DevOps gaps as of 2026-05-31)

1. **Admin dashboard** has no Dockerfile and is not in the CD pipeline — only `users_ui` is deployed
2. **S3 database backup** not automated — MongoDB data on EC2 is not backed up
3. **HTTPS/TLS** not configured — app runs on plain HTTP (no ACM cert, no ALB, no nginx SSL termination)
4. **Healthcheck endpoints** in docker-compose — no `healthcheck:` blocks, so compose doesn't restart on app crash
5. **Rollback mechanism** — no versioned rollback, deploy always pulls `latest`
6. **Secrets management** — secrets passed as plain env vars in compose; no AWS Secrets Manager integration
7. **Multi-developer workflow** — no staging environment; all devs push to `main` which triggers prod deploy
8. **Monitoring/alerting** — no CloudWatch alarms, no uptime checks, no error alerting
