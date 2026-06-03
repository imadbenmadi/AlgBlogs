# AlgBlogs — Architecture & System Overview

## What is AlgBlogs?

Algerian community blogging platform. Users publish posts, the platform enriches them with AI topics and engagement analytics, served via a data pipeline (Databricks → Delta Lake → FastAPI).

---

## Component Map

```
┌─────────────────────────────────────────────────────────────────┐
│                        INTERNET                                 │
│                                                                 │
│   algblogs.com          admin.algblogs.com                      │
│        │                       │                               │
│        ▼                       ▼                               │
│   ┌─────────────────────────────────────┐                      │
│   │       AWS CloudFront (CDN)          │                      │
│   └──────────────────┬──────────────────┘                      │
│                       │                                        │
│   ┌──────────────────────────────────────┐   eu-central-1      │
│   │ Prod EC2 (t3.small)                  │                     │
│   │  ┌────────────┐  ┌────────────────┐  │                     │
│   │  │ users_ui   │  │ admin_dashboard│  │                     │
│   │  │ :80        │  │ :3001          │  │                     │
│   │  └────────────┘  └────────────────┘  │                     │
│   │  ┌────────────────────────────────┐  │                     │
│   │  │ FastAPI :8000                  │  │                     │
│   │  └────────────────────────────────┘  │                     │
│   │  ┌────────────────────────────────┐  │                     │
│   │  │ MongoDB Replica Set            │  │                     │
│   │  │  mongo-primary   :27017 (R/W)  │  │                     │
│   │  │  mongo-secondary-1             │  │                     │
│   │  │  mongo-secondary-2             │  │                     │
│   │  └────────────────────────────────┘  │                     │
│   └──────────────────────────────────────┘                     │
│                                                                 │
│   ┌──────────────────────────────────────┐                     │
│   │ Staging EC2 (t3.micro)              │                      │
│   │  same stack, :staging image tags    │                      │
│   │  DB refreshed from prod on deploy   │                      │
│   └──────────────────────────────────────┘                     │
│                                                                 │
│   ┌──────────────────────────────────────┐                     │
│   │ Deployer EC2 (t3.micro)             │                      │
│   │  git clone AlgBlogs                 │                      │
│   │  ./deploy.sh prod|staging           │                      │
│   │  ssh-accessible via ~/.ssh/algblogs │                      │
│   └──────────────────────────────────────┘                     │
│                                                                 │
│   ┌──────────────────────────────────────┐                     │
│   │ S3 (algblogs-backups-prod)          │                      │
│   │  mongodb/<timestamp>/algblogs.gz    │                      │
│   │  30-day lifecycle expiry            │                      │
│   └──────────────────────────────────────┘                     │
│                                                                 │
│   ECR repos: algblogs-api-prod                                 │
│              algblogs-users-ui-prod                            │
│              algblogs-admin-dashboard-prod                     │
│                                                                 │
│   CloudWatch: CPU / StatusCheck alarms → SNS → email          │
└─────────────────────────────────────────────────────────────────┘
```

---

## Technology Stack

| Layer              | Technology                                                         |
| ------------------ | ------------------------------------------------------------------ |
| Users UI           | Next.js 14, TypeScript, Tailwind — port 3000 (nginx → 4200 in dev) |
| Admin Dashboard    | Next.js 14, TypeScript — port 3001 (nginx → 4201 in dev)           |
| Backend API        | FastAPI (Python 3.11), Uvicorn — port 8000                         |
| Auth/User Store    | MongoDB 7 — 3-node replica set (`algblogs-rs`)                     |
| Data Platform      | Databricks + Delta Lake + Apache Spark (data engineering module)   |
| Infrastructure     | Terraform 1.7.5, AWS eu-central-1 (Frankfurt)                      |
| Container Registry | Amazon ECR (3 repos: api, users_ui, admin_dashboard)               |
| CI/CD              | GitHub Actions + AWS OIDC (no long-lived keys)                     |
| Deployments        | SSM send-command (no SSH in automation)                            |
| Monitoring         | CloudWatch Alarms → SNS → email                                    |
| Backups            | S3, daily at 02:00 UTC, 30-day lifecycle                           |

---

## MongoDB Replica Set

3 containers on the same EC2 host (cost-effective, demonstrates HA concepts):

```
algblogs-rs
├── mongo-primary     (priority 2 — always preferred primary)
├── mongo-secondary-1 (priority 1 — failover)
└── mongo-secondary-2 (priority 1 — failover)
```

**Connection string:**

```
mongodb://mongo-primary:27017,mongo-secondary-1:27017,mongo-secondary-2:27017/?replicaSet=algblogs-rs
```

**Failover:** If primary goes down, MongoDB elects one secondary as new primary within ~10 seconds. App reconnects automatically.

---

## AWS Infrastructure Costs (estimate, eu-central-1)

| Resource                     | Cost/month     |
| ---------------------------- | -------------- |
| Prod EC2 t3.small (720h)     | ~$17           |
| Staging EC2 t3.micro (720h)  | ~$8.50         |
| Deployer EC2 t3.micro (720h) | ~$8.50         |
| ECR storage (3 repos)        | ~$1            |
| S3 backups                   | <$1            |
| CloudWatch                   | ~$1            |
| Elastic IPs (3)              | ~$11           |
| **Total**                    | **~$47/month** |

Stop staging/deployer EC2 when not in use to cut to ~$20/month.

---

## Branch Strategy

```
feature/my-feature
    │
    ▼  PR → review → merge
  staging  ─────────────────►  deploy_staging.yml  →  Staging EC2
    │
    ▼  PR → review → merge
   main    ─────────────────►  deploy_prod.yml     →  Prod EC2
```

- `main` and `staging` are **protected branches** — no direct push allowed
- Every merge goes through a Pull Request with the PR template
- CI runs on every PR: API smoke test + Next.js builds

---

## GitHub Secrets Required

| Secret            | Value                                |
| ----------------- | ------------------------------------ |
| `AWS_ROLE_ARN`    | OIDC role ARN from Terraform         |
| `JWT_SECRET`      | Strong random string (64+ chars)     |
| `ADMIN_EMAIL`     | Admin account email                  |
| `ADMIN_PASSWORD`  | Admin account password               |
| `PROD_API_URL`    | `https://api.algblogs.com` or EC2 IP |
| `STAGING_API_URL` | `http://<staging-ip>:8000`           |
