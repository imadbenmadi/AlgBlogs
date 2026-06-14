# AlgBlogs — Full Rebuild Guide

# Run this when you need to bring everything back up from zero

---

## Prerequisites

- AWS account (836763845679) with admin access
- GitHub repo: github.com/imadbenmadi/AlgBlogs
- WSL installed on Windows

---

## Step 1 — Create S3 bucket for Terraform state (once, skip if bucket exists)

In AWS CloudShell (eu-central-1):

```bash
aws s3 mb s3://algblogs-terraform-state --region eu-central-1
aws s3api put-bucket-versioning \
  --bucket algblogs-terraform-state \
  --versioning-configuration Status=Enabled
```

---

## Step 2 — Create EC2 key pair

```bash
mkdir -p ~/.ssh
aws ec2 create-key-pair \
  --key-name algblogs \
  --region eu-central-1 \
  --query 'KeyMaterial' \
  --output text > ~/.ssh/algblogs.pem
chmod 600 ~/.ssh/algblogs.pem
cat ~/.ssh/algblogs.pem
```

Copy the key output and save it locally in WSL:

```bash
# In WSL on your PC:
mkdir -p ~/.ssh
cat > ~/.ssh/algblogs.pem << 'EOF'
PASTE THE KEY HERE
EOF
chmod 600 ~/.ssh/algblogs.pem
```

---

## Step 3 — Create OIDC provider for GitHub Actions

```bash
aws iam create-open-id-connect-provider \
  --url https://token.actions.githubusercontent.com \
  --client-id-list sts.amazonaws.com \
  --thumbprint-list 6938fd4d98bab03faadb97b34396831e3780aea1
```

---

## Step 4 — Create IAM role for GitHub Actions

Go to **AWS Console → IAM → Roles → Create role**:

- Trusted entity type: **Web Identity**
- Identity provider: `token.actions.githubusercontent.com`
- Audience: `sts.amazonaws.com`
- Click Next
- GitHub organization: `imadbenmadi`
- GitHub repository: `AlgBlogs`
- GitHub branch: `*`
- Click Next
- Attach policy: **AdministratorAccess**
- Role name: `algblogs-github-actions-role`
- Create role

Then go to the role → **Trust relationships → Edit trust policy** and replace with:

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {
                "Federated": "arn:aws:iam::836763845679:oidc-provider/token.actions.githubusercontent.com"
            },
            "Action": "sts:AssumeRoleWithWebIdentity",
            "Condition": {
                "StringEquals": {
                    "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
                },
                "StringLike": {
                    "token.actions.githubusercontent.com:sub": "repo:imadbenmadi/AlgBlogs:*"
                }
            }
        }
    ]
}
```

---

## Step 5 — Set GitHub Secrets

Go to **GitHub → AlgBlogs repo → Settings → Secrets and variables → Actions → New repository secret**:

| Secret            | Value                                                         |
| ----------------- | ------------------------------------------------------------- |
| `AWS_ROLE_ARN`    | `arn:aws:iam::836763845679:role/algblogs-github-actions-role` |
| `JWT_SECRET`      | run `openssl rand -hex 32` to generate                        |
| `ADMIN_EMAIL`     | `imadbenmadi@gmail.com`                                       |
| `ADMIN_PASSWORD`  | `ALGBLOGS_Imadimad05052004@`                                  |
| `PROD_API_URL`    | leave blank for now                                           |
| `STAGING_API_URL` | leave blank for now                                           |

---

## Step 6 — Run Terraform

In CloudShell:

```bash
# Clone the repo
git clone https://YOUR_GITHUB_TOKEN@github.com/imadbenmadi/AlgBlogs.git
cd AlgBlogs/infrastructure/terraform_app

# Install Terraform
sudo yum-config-manager --add-repo https://rpm.releases.hashicorp.com/AmazonLinux/hashicorp.repo
sudo yum install -y terraform

# Init and apply
terraform init
terraform apply \
  -var="jwt_secret=$(openssl rand -hex 32)" \
  -var="admin_email=imadbenmadi@gmail.com" \
  -var="admin_password=ALGBLOGS_Imadimad05052004@" \
  -auto-approve
```

Note the outputs — you'll need these IPs:

- `app_public_ip` → prod EC2
- `staging_public_ip` → staging EC2
- `deployer_public_ip` → deployer EC2

Update GitHub secrets with:

- `PROD_API_URL` = `http://<app_public_ip>:8000`
- `STAGING_API_URL` = `http://<staging_public_ip>:8000`

---

## Step 7 — Fix Terraform CloudWatch bug (if needed)

If terraform apply fails with CloudWatch dashboard error, run:

```bash
awk '/Prod Network In\/Out/{found=1} found && /view.*timeSeries/{print; print "          region  = var.aws_region"; found=0; next} 1' cloudwatch.tf > cloudwatch_fixed.tf
mv cloudwatch_fixed.tf cloudwatch.tf
terraform apply \
  -var="jwt_secret=$(openssl rand -hex 32)" \
  -var="admin_email=imadbenmadi@gmail.com" \
  -var="admin_password=ALGBLOGS_Imadimad05052004@" \
  -auto-approve
```

---

## Step 8 — Install Docker Compose on each EC2

Connect to each EC2 via **AWS Console → Systems Manager → Session Manager → Start session**, then run on each one:

```bash
sudo mkdir -p /usr/local/lib/docker/cli-plugins
sudo curl -SL https://github.com/docker/compose/releases/download/v2.24.0/docker-compose-linux-x86_64 \
  -o /usr/local/lib/docker/cli-plugins/docker-compose
sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
sudo docker compose version
```

---

## Step 9 — Create /opt/algblogs on prod EC2

Connect to **algblogs-app-prod** via Session Manager and run:

```bash
sudo mkdir -p /opt/algblogs
sudo chmod 777 /opt/algblogs

# Create docker-compose.yml (replace IP with actual prod IP from terraform output)
python3 -c "
content = '''services:
  mongo:
    image: mongo:7
    ports:
      - 27017:27017
    volumes:
      - mongo_data:/data/db
  api:
    image: 836763845679.dkr.ecr.eu-central-1.amazonaws.com/algblogs-api-prod:latest
    ports:
      - 8000:8000
    environment:
      ALGBLOGS_AUTH_STORE: mongo
      ALGBLOGS_MONGO_URI: mongodb://mongo:27017
      ALGBLOGS_MONGO_DB: algblogs
      ALGBLOGS_ENV: prod
      JWT_SECRET: changeme
      ADMIN_EMAIL: imadbenmadi@gmail.com
      ADMIN_PASSWORD: ALGBLOGS_Imadimad05052004@
      ALGBLOGS_CORS_ORIGINS: http://PROD_IP:3000,http://PROD_IP:3001
    depends_on:
      - mongo
  users_ui:
    image: 836763845679.dkr.ecr.eu-central-1.amazonaws.com/algblogs-users-ui-prod:latest
    ports:
      - 3000:3000
    depends_on:
      - api
  admin_dashboard:
    image: 836763845679.dkr.ecr.eu-central-1.amazonaws.com/algblogs-admin-dashboard-prod:latest
    ports:
      - 3001:3001
    depends_on:
      - api
volumes:
  mongo_data:'''
open('/opt/algblogs/docker-compose.yml','w').write(content)
print('done')
"
```

---

## Step 10 — Create /opt/algblogs on staging EC2

Connect to **algblogs-app-staging** via Session Manager and run:

```bash
sudo mkdir -p /opt/algblogs
sudo chmod 777 /opt/algblogs

python3 -c "
content = '''services:
  mongo:
    image: mongo:7
    ports:
      - 27017:27017
    volumes:
      - mongo_data:/data/db
  api:
    image: 836763845679.dkr.ecr.eu-central-1.amazonaws.com/algblogs-api-prod:staging
    ports:
      - 8000:8000
    environment:
      ALGBLOGS_AUTH_STORE: mongo
      ALGBLOGS_MONGO_URI: mongodb://mongo:27017
      ALGBLOGS_MONGO_DB: algblogs
      ALGBLOGS_ENV: staging
      JWT_SECRET: changeme
      ADMIN_EMAIL: imadbenmadi@gmail.com
      ADMIN_PASSWORD: ALGBLOGS_Imadimad05052004@
      ALGBLOGS_CORS_ORIGINS: http://STAGING_IP:3000,http://STAGING_IP:3001
    depends_on:
      - mongo
  users_ui:
    image: 836763845679.dkr.ecr.eu-central-1.amazonaws.com/algblogs-users-ui-prod:staging
    ports:
      - 3000:3000
    depends_on:
      - api
  admin_dashboard:
    image: 836763845679.dkr.ecr.eu-central-1.amazonaws.com/algblogs-admin-dashboard-prod:staging
    ports:
      - 3001:3001
    depends_on:
      - api
volumes:
  mongo_data:'''
open('/opt/algblogs/docker-compose.yml','w').write(content)
print('done')
"
```

---

## Step 11 — Open security group ports

Go to **AWS Console → EC2 → Security Groups**:

For **algblogs-app-sg** (prod) and **algblogs-staging-sg** — add inbound rules:

| Type       | Port | Source    |
| ---------- | ---- | --------- |
| Custom TCP | 3000 | 0.0.0.0/0 |
| Custom TCP | 3001 | 0.0.0.0/0 |

(Port 8000 is already open from Terraform)

---

## Step 12 — Trigger first deployment

Push anything to staging branch to trigger GitHub Actions:

```bash
cd AlgBlogs
git checkout staging
git commit --allow-empty -m "trigger deploy"
git push origin staging
```

Watch **GitHub → Actions** tab — it will build images, push to ECR, and deploy to staging automatically.

For prod: open a PR from staging → main on GitHub and merge it.

---

## Verify everything is running

```
http://PROD_IP:3000        → Users UI
http://PROD_IP:3001        → Admin Dashboard
http://PROD_IP:8000/health → API health check

Admin login:
  Email:    imadbenmadi@gmail.com
  Password: ALGBLOGS_Imadimad05052004@
```

---

## AWS Account info

- Account ID: `836763845679`
- Region: `eu-central-1` (Frankfurt)
- Terraform state bucket: `algblogs-terraform-state` (keep this, don't delete)
- Backup bucket: `algblogs-backups-prod` (keep this, don't delete)
