# AlgBlogs — Full Rebuild Guide
Everything needed to go from zero to fully running platform on AWS.

---

## What you need before starting
- AWS account (ID: `836763845679`) logged in at console.aws.amazon.com
- GitHub account: `imadbenmadi`
- Windows PC with WSL installed
- VS Code with the repo open

---

## PHASE 1 — AWS Console cleanup checklist (before rebuilding)

If you are rebuilding after a previous teardown, check these are gone:

1. **EC2 → Elastic IPs** → select all → Actions → Release Elastic IP addresses
2. **EC2 → Key Pairs** → delete `algblogs` if it exists
3. **IAM → Roles** → delete `algblogs-github-actions-role` if it exists
4. **IAM → Identity providers** → delete `token.actions.githubusercontent.com` if it exists

If S3 buckets `algblogs-terraform-state` and `algblogs-backups-prod` still exist, keep them — skip Step 2 below.

---

## PHASE 2 — Bootstrap (one time, manual)

### Step 1 — Open AWS CloudShell

Go to console.aws.amazon.com → make sure region is **Europe (Frankfurt) eu-central-1** → click the **>_** CloudShell icon in the top bar.

If CloudShell says "account verification in progress" — go to EC2 → try launching a t2.micro → that triggers verification. Wait 30 min and try CloudShell again.

---

### Step 2 — Create S3 bucket for Terraform state

In CloudShell:

```bash
aws s3 mb s3://algblogs-terraform-state --region eu-central-1
aws s3api put-bucket-versioning \
  --bucket algblogs-terraform-state \
  --versioning-configuration Status=Enabled
```

If it says bucket already exists — it's fine, skip this step.

---

### Step 3 — Create EC2 key pair

In CloudShell:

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

**IMPORTANT:** Copy the entire output (from `-----BEGIN RSA PRIVATE KEY-----` to `-----END RSA PRIVATE KEY-----`) and save it. You need it in Step 4 and for SSH later.

---

### Step 4 — Save the key in WSL (on your PC)

Open WSL on your PC and run:

```bash
mkdir -p ~/.ssh
cat > ~/.ssh/algblogs.pem << 'EOF'
-----BEGIN RSA PRIVATE KEY-----
PASTE YOUR KEY HERE
-----END RSA PRIVATE KEY-----
EOF
chmod 600 ~/.ssh/algblogs.pem
```

Also save it as a file on Windows at:
`C:\Users\imadb\OneDrive\Bureau\algblogs.pem`

To use SSH from Windows CMD (fix permissions):
```cmd
icacls "C:\Users\imadb\OneDrive\Bureau\algblogs.pem" /inheritance:r /grant:r "%USERNAME%:R"
```

---

### Step 5 — Create OIDC provider for GitHub Actions

In CloudShell:

```bash
aws iam create-open-id-connect-provider \
  --url https://token.actions.githubusercontent.com \
  --client-id-list sts.amazonaws.com \
  --thumbprint-list 6938fd4d98bab03faadb97b34396831e3780aea1
```

Expected output: `"OpenIDConnectProviderArn": "arn:aws:iam::836763845679:oidc-provider/token.actions.githubusercontent.com"`

---

### Step 6 — Create IAM role for GitHub Actions

Go to **AWS Console → IAM → Roles → Create role**:

1. Trusted entity type: **Web Identity**
2. Identity provider: `token.actions.githubusercontent.com`
3. Audience: `sts.amazonaws.com`
4. Click Next
5. GitHub organization: `imadbenmadi`
6. GitHub repository: `AlgBlogs`
7. GitHub branch: `*`
8. Click Next
9. Search and select: **AdministratorAccess**
10. Click Next
11. Role name: `algblogs-github-actions-role`
12. Click **Create role**

After creating — click the role → **Trust relationships → Edit trust policy** → replace everything with:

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

Click **Update policy**.

---

### Step 7 — Set GitHub Secrets

Go to **github.com/imadbenmadi/AlgBlogs → Settings → Secrets and variables → Actions → Secrets tab → New repository secret**

Add these one by one:

| Secret | Value |
|--------|-------|
| `AWS_ROLE_ARN` | `arn:aws:iam::836763845679:role/algblogs-github-actions-role` |
| `JWT_SECRET` | generate with: `openssl rand -hex 32` in CloudShell |
| `ADMIN_EMAIL` | `imadbenmadi@gmail.com` |
| `ADMIN_PASSWORD` | `ALGBLOGS_Imadimad05052004@` |
| `PROD_API_URL` | leave blank for now |
| `STAGING_API_URL` | leave blank for now |

---

## PHASE 3 — Provision infrastructure with Terraform

### Step 8 — Install Terraform and clone repo in CloudShell

```bash
# Install Terraform
sudo yum-config-manager --add-repo https://rpm.releases.hashicorp.com/AmazonLinux/hashicorp.repo
sudo yum install -y terraform
terraform version

# Generate a GitHub classic token first:
# GitHub → profile Settings → Developer settings → Personal access tokens → Tokens (classic)
# → Generate new token (classic) → check "repo" scope → copy it

# Clone repo
git clone https://YOUR_GITHUB_TOKEN@github.com/imadbenmadi/AlgBlogs.git
cd AlgBlogs/infrastructure/terraform_app
ls
# Should see: cloudwatch.tf  main.tf  outputs.tf  staging.tf  deployer.tf  variables.tf  userdata.sh.tmpl
```

---

### Step 9 — Fix known Terraform bugs before applying

```bash
# Fix 1: bash variable in userdata template conflicts with Terraform syntax
sed -i 's/ENV=\${1:-staging}/ENV=$${1:-staging}/g' userdata.sh.tmpl

# Fix 2: CloudWatch dashboard missing region in third widget
awk '/Prod Network In\/Out/{found=1} found && /view.*timeSeries/{print; print "          region  = var.aws_region"; found=0; next} 1' cloudwatch.tf > cloudwatch_fixed.tf
mv cloudwatch_fixed.tf cloudwatch.tf

# Fix 3: Non-ASCII character in deployer security group description
sed -i 's/AlgBlogs deployer SG \xe2\x80\x94 SSH + outbound only/AlgBlogs deployer SG - SSH + outbound only/g' deployer.tf
```

---

### Step 10 — Run Terraform

```bash
terraform init

# Preview what will be created
terraform plan \
  -var="jwt_secret=$(openssl rand -hex 32)" \
  -var="admin_email=imadbenmadi@gmail.com" \
  -var="admin_password=ALGBLOGS_Imadimad05052004@"

# Apply (creates everything — takes 3-5 min)
terraform apply \
  -var="jwt_secret=$(openssl rand -hex 32)" \
  -var="admin_email=imadbenmadi@gmail.com" \
  -var="admin_password=ALGBLOGS_Imadimad05052004@" \
  -auto-approve
```

Note the outputs — you will need these IPs:

```
app_public_ip      = X.X.X.X   ← PROD
staging_public_ip  = X.X.X.X   ← STAGING
deployer_public_ip = X.X.X.X   ← DEPLOYER
```

---

### Step 11 — Update GitHub secrets with real IPs

Go back to **GitHub → Secrets** and update:

| Secret | Value |
|--------|-------|
| `PROD_API_URL` | `http://PROD_IP:8000` |
| `STAGING_API_URL` | `http://STAGING_IP:8000` |

---

## PHASE 4 — Configure EC2 instances manually

These steps are needed because the EC2s need Docker Compose and the app config files.
Do each one via **AWS Console → Systems Manager → Session Manager → Start session → select the instance**.

---

### Step 12 — Configure PROD EC2 (algblogs-app-prod)

Connect via Session Manager. Then run:

```bash
# Install Docker Compose plugin
sudo mkdir -p /usr/local/lib/docker/cli-plugins
sudo curl -SL https://github.com/docker/compose/releases/download/v2.24.0/docker-compose-linux-x86_64 \
  -o /usr/local/lib/docker/cli-plugins/docker-compose
sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
sudo docker compose version

# Create app directory
sudo mkdir -p /opt/algblogs
sudo chmod 777 /opt/algblogs

# Create docker-compose.yml (replace PROD_IP with real prod IP from terraform output)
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

# Create deploy script
python3 -c "
deploy = '''#!/bin/bash
set -euo pipefail
REGION=eu-central-1
ACCOUNT_ID=\$(aws sts get-caller-identity --query Account --output text)
ECR_BASE=\${ACCOUNT_ID}.dkr.ecr.\${REGION}.amazonaws.com
cd /opt/algblogs
aws ecr get-login-password --region \${REGION} | docker login --username AWS --password-stdin \${ECR_BASE}
docker compose pull
docker compose up -d --remove-orphans
docker image prune -f
echo DEPLOY_OK
'''
open('/opt/algblogs/deploy.sh','w').write(deploy)
print('done')
"
chmod +x /opt/algblogs/deploy.sh
ls -la /opt/algblogs/
```

---

### Step 13 — Configure STAGING EC2 (algblogs-app-staging)

Connect via Session Manager. Then run:

```bash
sudo mkdir -p /usr/local/lib/docker/cli-plugins
sudo curl -SL https://github.com/docker/compose/releases/download/v2.24.0/docker-compose-linux-x86_64 \
  -o /usr/local/lib/docker/cli-plugins/docker-compose
sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose

sudo mkdir -p /opt/algblogs
sudo chmod 777 /opt/algblogs

# Replace STAGING_IP with real staging IP from terraform output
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

python3 -c "
deploy = '''#!/bin/bash
set -euo pipefail
REGION=eu-central-1
ACCOUNT_ID=\$(aws sts get-caller-identity --query Account --output text)
ECR_BASE=\${ACCOUNT_ID}.dkr.ecr.\${REGION}.amazonaws.com
cd /opt/algblogs
aws ecr get-login-password --region \${REGION} | docker login --username AWS --password-stdin \${ECR_BASE}
docker compose pull
docker compose up -d --remove-orphans
docker image prune -f
echo DEPLOY_OK
'''
open('/opt/algblogs/deploy.sh','w').write(deploy)
print('done')
"
chmod +x /opt/algblogs/deploy.sh
ls -la /opt/algblogs/
```

---

### Step 14 — Configure DEPLOYER EC2 (algblogs-deployer)

Connect via **SSH from WSL** (not Session Manager):

```bash
ssh -i ~/.ssh/algblogs.pem ec2-user@DEPLOYER_IP
```

Then run:

```bash
# Install git
sudo yum install -y git

# Generate a GitHub classic token (see Step 8 above for instructions)
# Then clone the repo
mkdir -p ~/projects
cd ~/projects
git clone https://YOUR_GITHUB_TOKEN@github.com/imadbenmadi/AlgBlogs.git
ls ~/projects/AlgBlogs
```

---

## PHASE 5 — Open firewall ports

### Step 15 — Add missing security group rules

Go to **AWS Console → EC2 → Security Groups**:

**For algblogs-app-sg (prod)** → Edit inbound rules → Add:
| Type | Port | Source |
|------|------|--------|
| Custom TCP | 3000 | 0.0.0.0/0 |
| Custom TCP | 3001 | 0.0.0.0/0 |

**For algblogs-staging-sg** → Edit inbound rules → Add:
| Type | Port | Source |
|------|------|--------|
| Custom TCP | 3000 | 0.0.0.0/0 |
| Custom TCP | 3001 | 0.0.0.0/0 |

Port 8000 is already added by Terraform — only 3000 and 3001 need to be added manually.

---

## PHASE 6 — Trigger first deployment

### Step 16 — Push to staging to trigger GitHub Actions

From your PC in the AlgBlogs folder (Windows CMD or WSL):

```bash
cd AlgBlogs
git checkout staging
git commit --allow-empty -m "trigger deploy"
git push origin staging
```

Go to **github.com/imadbenmadi/AlgBlogs → Actions tab** and watch the pipeline run. It will:
1. Build 3 Docker images
2. Push them to ECR
3. Deploy to staging EC2 via SSM

For prod: open a PR from `staging → main` on GitHub and merge it.

---

### Step 17 — First time: manually start containers (if pipeline hasn't run yet)

If you need the app running before the pipeline has pushed images, connect via Session Manager to each EC2 and run:

```bash
# Login to ECR
ACCOUNT_ID=$(sudo aws sts get-caller-identity --query Account --output text)
sudo aws ecr get-login-password --region eu-central-1 | \
  sudo docker login --username AWS --password-stdin \
  ${ACCOUNT_ID}.dkr.ecr.eu-central-1.amazonaws.com

# Start containers
cd /opt/algblogs
sudo docker compose up -d
sudo docker compose ps
```

---

## PHASE 7 — Verify

### Step 18 — Check everything is running

Replace IPs with your actual terraform outputs:

```
http://PROD_IP:3000         → Users UI (public app)
http://PROD_IP:3001         → Admin Dashboard
http://PROD_IP:8000/health  → API health (should return {"status":"healthy"})

http://STAGING_IP:3000      → Staging Users UI
http://STAGING_IP:8000/health → Staging API health
```

Admin login (prod and staging):
- Email: `imadbenmadi@gmail.com`
- Password: `ALGBLOGS_Imadimad05052004@`

---

## Daily workflow (after everything is running)

```bash
# Deploy to staging (automatic)
git add .
git commit -m "your change"
git push origin staging
# → GitHub Actions builds and deploys automatically

# Deploy to prod
# Go to GitHub → Pull requests → New pull request
# base: main ← compare: staging → Create PR → Merge
# → GitHub Actions deploys to prod automatically
```

---

## Emergency commands

### SSH into deployer (only EC2 with open SSH)
```bash
# From WSL
ssh -i ~/.ssh/algblogs.pem ec2-user@DEPLOYER_IP
```

### Connect to prod or staging via SSM (no SSH needed)
```bash
# From AWS CLI (or use AWS Console → Systems Manager → Session Manager)
aws ssm start-session --target INSTANCE_ID --region eu-central-1
```

Instance IDs (update these after each terraform apply — they change):
- Prod: shown in terraform output as `app_instance_id`
- Staging: shown as `staging_instance_id`
- Deployer: shown as `deployer_instance_id`

### Restart containers manually on any EC2
```bash
# Inside SSM session
cd /opt/algblogs
sudo docker compose down
sudo docker compose up -d
sudo docker compose ps
```

### View API logs
```bash
sudo docker logs algblogs-api-1 --tail 50 -f
```

### Rollback to previous version
```bash
# Inside SSM session on prod
sudo /opt/algblogs/rollback.sh <git-sha>
# Example: sudo /opt/algblogs/rollback.sh abc1234
```

---

## Teardown (to stop all charges)

### Option A — Stop instances (keep setup, easy restart)
Go to **EC2 → Instances → select all 3 → Instance State → Stop**
- No compute charges while stopped
- Elastic IPs cost ~$1.2/month each (3 IPs = ~$3.6/month)
- To also stop Elastic IP charges: **EC2 → Elastic IPs → select all → Actions → Release**
- Note: releasing Elastic IPs means IPs will change on next start

### Option B — Terminate everything (zero charges)
Go to **EC2 → Instances → select all 3 → Instance State → Terminate**

Then release Elastic IPs:
**EC2 → Network & Security → Elastic IPs → select all → Actions → Release Elastic IP addresses**

Keep the S3 buckets — they cost cents and store your Terraform state.

To rebuild after terminating — follow this guide from Phase 3 (Step 8).

---

## AWS Account reference

| Resource | Value |
|----------|-------|
| Account ID | `836763845679` |
| Region | `eu-central-1` (Frankfurt) |
| IAM role | `arn:aws:iam::836763845679:role/algblogs-github-actions-role` |
| Terraform state S3 | `algblogs-terraform-state` |
| Backups S3 | `algblogs-backups-prod` |
| ECR API repo | `836763845679.dkr.ecr.eu-central-1.amazonaws.com/algblogs-api-prod` |
| ECR Users UI repo | `836763845679.dkr.ecr.eu-central-1.amazonaws.com/algblogs-users-ui-prod` |
| ECR Admin repo | `836763845679.dkr.ecr.eu-central-1.amazonaws.com/algblogs-admin-dashboard-prod` |
| CloudWatch dashboard | `https://eu-central-1.console.aws.amazon.com/cloudwatch/home?region=eu-central-1#dashboards:name=algblogs-overview` |

## GitHub reference

| Item | Value |
|------|-------|
| Repo | `github.com/imadbenmadi/AlgBlogs` |
| Staging branch | `staging` → auto deploys to staging EC2 |
| Main branch | `main` → auto deploys to prod EC2 |
| Actions tab | `github.com/imadbenmadi/AlgBlogs/actions` |