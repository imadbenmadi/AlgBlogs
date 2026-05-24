# AlgBlogs — How to run + AWS deploy (MongoDB + CI/CD)

This repo already has a working platform:

- **API**: FastAPI (Python) in `api/`
- **Users UI**: Next.js in `users_ui/`
- **Admin dashboard**: Next.js in `admin_dashboard/`

For the DevOps semester rubric, the platform is upgraded so you can:

- run locally with **MongoDB** (NoSQL) using Docker Compose
- deploy to **AWS** using Terraform
- deploy automatically with **GitHub Actions** (build → push to ECR → restart via SSM)

## 0) What you need installed (local)

Windows recommended installs:

- **Git**
- **Docker Desktop** (enable WSL2 backend)
- (optional) **Node 20+** and **Python 3.11+** if you want to run without Docker

## 1) Run locally (easiest): Docker Compose + MongoDB

From the repo root:

```bash
docker compose -f docker-compose.local.yml up --build
```

Open:

- Users UI: http://localhost:3000
- API health: http://localhost:8000/health
- API docs (Swagger): http://localhost:8000/docs

Default admin credentials (dev):

- email: `admin@admin.com`
- password: `admin1234`

Stop:

```bash
docker compose -f docker-compose.local.yml down
```

### Local settings (MongoDB vs SQLite)

The API supports two auth/user storage modes:

- default: **SQLite** (no extra setup)
- upgrade: **MongoDB** (NoSQL) by env vars

`docker-compose.local.yml` already runs the API in Mongo mode:

- `ALGBLOGS_AUTH_STORE=mongo`
- `ALGBLOGS_MONGO_URI=mongodb://mongo:27017`
- `ALGBLOGS_MONGO_DB=algblogs`

## 2) Run locally (without Docker): PowerShell launcher

There is a Windows launcher that starts the dev stack:

```powershell
./run_all.ps1
```

If you want “production mode” locally (requires env vars):

```powershell
./run_all.ps1 -Production
```

If you get port conflicts, it usually fixes them automatically (it stops anything listening on 8000/3000/3001). If not, run:

```powershell
./stop_all.ps1 -Force
```

## 3) AWS deployment overview

The AWS deployment uses:

- **Terraform** stack in `infrastructure/terraform_app/`
- **ECR** repositories for `api` and `users_ui` images
- **EC2** (single VM) that runs Docker Compose
- **MongoDB** runs as a container on the VM (internal only)
- **SSM** to run `/opt/algblogs/deploy.sh` from CI/CD

After deploy:

- UI: `http://<EC2_ELASTIC_IP>`
- API: `http://<EC2_ELASTIC_IP>:8000`

## 4) One-time AWS prerequisites

### 4.1 Create an S3 bucket for Terraform state (one time)

Terraform is configured with an S3 backend in `infrastructure/terraform_app/main.tf`.

1. Create an S3 bucket (must be globally unique), for example:

- `algblogs-terraform-state-yourname`

2. Edit `infrastructure/terraform_app/main.tf` and set:

- `backend "s3" { bucket = "..." }`

Important: the S3 bucket must exist **before** `terraform init` runs.

### 4.2 Create a GitHub Actions AWS role (OIDC)

The workflow `.github/workflows/deploy_aws.yml` uses OIDC (no long-lived AWS keys).

You must create an IAM role in AWS that trusts GitHub OIDC and has permissions for:

- Terraform resources it creates (EC2, EIP, SG, IAM role/profile, ECR)
- ECR push/pull
- SSM SendCommand + read invocation

For a semester project demo, the simplest is to attach a broad policy (like admin) to the role. If you need a tighter policy later, you can restrict it.

## 5) Set required GitHub Secrets

In your GitHub repo settings → **Secrets and variables** → **Actions**, create:

- `AWS_ROLE_ARN` — IAM role to assume (OIDC)
- `JWT_SECRET` — random string used by the API
- `ADMIN_EMAIL` — admin email (example: `admin@admin.com`)
- `ADMIN_PASSWORD` — admin password (example: `admin1234`)

## 6) Deploy to AWS (CI/CD)

Once the bucket + role + secrets are set:

1. Push to `main`.
2. GitHub Actions runs `Deploy (AWS)`:
    - `terraform apply` in `infrastructure/terraform_app/`
    - build & push Docker images to ECR
    - SSM runs `sudo /opt/algblogs/deploy.sh` on the EC2 instance
3. The workflow prints the URLs at the end.

## 7) Common problems / quick fixes

- **Docker build fails on Windows**: ensure Docker Desktop is running and WSL2 is enabled.
- **Port already in use**: stop local servers or run `./stop_all.ps1 -Force`, then retry.
- **CI deploy fails on `terraform init`**: usually the state bucket doesn’t exist or the backend bucket name is wrong in `infrastructure/terraform_app/main.tf`.
- **SSM not ready**: EC2 needs a couple minutes after first creation; the deploy workflow waits, but brand new accounts/VPCs sometimes take longer.
- **UI can’t call API in AWS**: the UI image is built with `NEXT_PUBLIC_API_URL=http://<EIP>:8000`. If you recreated the EIP, redeploy so the UI image is rebuilt.

## 8) Files you’ll care about

- Local run: `docker-compose.local.yml`
- API: `api/main.py`, `api/requirements.txt`
- UI: `users_ui/`
- AWS Terraform: `infrastructure/terraform_app/`
- CI: `.github/workflows/ci.yml`
- Deploy: `.github/workflows/deploy_aws.yml`
