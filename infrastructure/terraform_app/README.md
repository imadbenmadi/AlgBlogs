# AlgBlogs App Infrastructure (AWS)

This Terraform stack provisions a **single EC2 instance** running the AlgBlogs app via Docker Compose:

- `users_ui` (Next.js) on **port 80**
- `api` (FastAPI) on **port 8000**
- `mongo` (MongoDB) **internal only** (not exposed publicly)

This is intentionally the simplest AWS deployment that still satisfies the DevOps semester rubric:

- IaC (`terraform apply`) provisions compute + security + ECR
- App deploy is automated via CI/CD (GitHub Actions builds/pushes images + SSM restart)
- Backend database is MongoDB (running on the VM — allowed by the rubric, even if not ideal)

## Prereqs

- AWS account
- Terraform >= 1.5
- An S3 bucket for Terraform state (create once)

## 1) Create the Terraform state bucket (one time)

Pick a unique bucket name and create it once, e.g.

- `algblogs-terraform-state-<yourname>`

Then update the `backend "s3"` block in `main.tf` to use your bucket name (the bucket must already exist before `terraform init`).

## 2) Configure variables

Create `terraform.tfvars` in this folder:

```hcl
aws_region    = "eu-central-1"
project_name  = "algblogs"
environment   = "prod"

# App secrets (for the demo; keep them in GitHub Secrets for CI/CD)
jwt_secret     = "change-me"
admin_email    = "admin@admin.com"
admin_password = "admin1234"
```

## 3) Deploy infrastructure

```bash
terraform init
terraform apply
```

## 4) Deploy the app (CI/CD)

After infra exists, GitHub Actions will:

- build Docker images for `api` and `users_ui`
- push them to ECR
- call SSM to run `deploy.sh` on the instance

See the root guide: `explaanation.md` (at the repo root)
