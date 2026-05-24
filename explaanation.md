# AlgBlogs — DevOps guide (local run + AWS deploy + CI/CD)

This repository contains a complete platform (product + data + operations):

- API: FastAPI (Python)
- Users UI: Next.js
- Admin dashboard: Next.js
- Data platform: pipelines + schemas + quality artifacts

This document is written in a DevOps-module style: it explains what you can demo, how to run locally, how to deploy to AWS, and how CI/CD is wired.

## What this project demonstrates (DevOps rubric mapping)

- Containerization: Dockerfiles for API and UI + Docker Compose for local runs
- IaC: Terraform provisions AWS resources (EC2 + ECR + IAM + security group + elastic IP)
- CI: GitHub Actions builds and runs a basic API smoke test
- CD: GitHub Actions deploys to AWS (push images to ECR + restart the VM via SSM)
- Secrets management: app secrets are injected via GitHub Secrets / Terraform variables

## Prerequisites (local)

Recommended on Windows:

- Git
- Docker Desktop (WSL2 backend enabled)

Optional (only if you want to run without Docker):

- Node.js 20+
- Python 3.11+

## Local run (recommended): Docker Compose + MongoDB

From the repo root:

```bash
docker compose -f docker-compose.local.yml up --build
```

Open:

- Users UI: http://localhost:3000
- API health: http://localhost:8000/health
- API docs: http://localhost:8000/docs

Dev admin credentials:

- email: admin@admin.com
- password: admin1234

Stop:

```bash
docker compose -f docker-compose.local.yml down
```

### Local database mode (MongoDB vs SQLite)

The API supports two auth/user storage modes:

- SQLite (default): simplest, no extra services
- MongoDB (NoSQL): enabled by environment variables

`docker-compose.local.yml` runs the API in Mongo mode:

- `ALGBLOGS_AUTH_STORE=mongo`
- `ALGBLOGS_MONGO_URI=mongodb://mongo:27017`
- `ALGBLOGS_MONGO_DB=algblogs`

## Local run (alternative): Windows launcher scripts

If you prefer to run without Docker, the repo provides scripts that start/stop services:

```powershell
./run_all.ps1
```

If ports are busy:

```powershell
./stop_all.ps1 -Force
```

## CI pipeline (what runs on every PR)

CI is defined in `.github/workflows/ci.yml`:

- API
    - installs Python deps
    - `compileall` to catch syntax/import issues
    - starts Uvicorn and runs `api/openapi_sweep_test.py`
- Users UI
    - installs Node deps
    - runs `npm run build`

## AWS deployment architecture (simple but real)

The AWS app deployment uses the Terraform stack in `infrastructure/terraform_app/`:

- EC2: runs Docker and Docker Compose
- ECR: stores the built images for `api` and `users_ui`
- SSM: CI/CD runs commands on the EC2 instance without SSH
- MongoDB: runs as a container on the VM (internal only)
- Elastic IP: stable public IP for demo links

After deploy:

- UI: `http://<elastic-ip>`
- API: `http://<elastic-ip>:8000` (Swagger at `/docs`)

## AWS prerequisites (one time)

### 1) Terraform state bucket (S3)

Terraform uses an S3 backend configured in `infrastructure/terraform_app/main.tf`.

1. Create an S3 bucket (must be globally unique)
2. Update the backend bucket name in `infrastructure/terraform_app/main.tf`

Important: the bucket must exist before `terraform init` runs.

### 2) GitHub Actions role (OIDC)

The deployment workflow assumes an AWS IAM role via GitHub OIDC (no long-lived AWS keys).

The role must allow:

- Terraform-managed resources (EC2/EIP/SG/IAM/ECR)
- ECR push/pull
- SSM SendCommand + read command status

## Required GitHub Secrets

Create these in GitHub → Settings → Secrets and variables → Actions:

- `AWS_ROLE_ARN`
- `JWT_SECRET`
- `ADMIN_EMAIL`
- `ADMIN_PASSWORD`

## Deploy to AWS (CI/CD)

Deployment is defined in `.github/workflows/deploy_aws.yml`.

On every push to `main`:

1. `terraform apply` provisions/updates infra
2. Docker images are built and pushed to ECR
3. SSM runs `sudo /opt/algblogs/deploy.sh` on the EC2 instance to pull and restart containers

The workflow prints the final UI/API URLs at the end.

## Demo checklist (for your module presentation)

- Local run: show `docker compose ... up --build` and open the UI + API docs
- CI: open GitHub Actions and show the CI job passing on a PR
- IaC: show `infrastructure/terraform_app/` and a Terraform apply in Actions
- CD: show ECR images + SSM command execution
- Live app: open the public Elastic IP URL and show API `/docs`

## Common issues

- Docker on Windows: ensure Docker Desktop is running (WSL2 enabled)
- `terraform init` fails: backend bucket name is wrong or bucket doesn’t exist
- SSM not ready: a brand-new instance can take 1–3 minutes to appear in SSM
- UI can’t call API in AWS: redeploy so the UI image is rebuilt with the current Elastic IP

## Key files

- Local: `docker-compose.local.yml`, `run_all.ps1`
- API: `api/main.py`, `api/Dockerfile`, `api/requirements.txt`
- UI: `users_ui/Dockerfile`
- AWS IaC: `infrastructure/terraform_app/`
- CI: `.github/workflows/ci.yml`
- CD: `.github/workflows/deploy_aws.yml`
