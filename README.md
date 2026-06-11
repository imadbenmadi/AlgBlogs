# AlgBlogs — Ops Reference

## Servers

| Server     | IP              | Purpose                          |
| ---------- | --------------- | -------------------------------- |
| Production | `3.70.93.229`   | Live app — `:latest` images      |
| Staging    | `54.93.178.21`  | Test env — `:staging` images     |
| Deployer   | `18.199.32.158` | SSH bastion — emergency ops only |

**App URLs:**

- Users UI prod: `http://3.70.93.229:3000`
- Admin dashboard prod: `http://3.70.93.229:3001`
- API health prod: `http://3.70.93.229:8000/health`
- Users UI staging: `http://54.93.178.21:3000`
- Admin dashboard staging: `http://54.93.178.21:3001`

**Admin credentials (prod & staging):**

- Email: `imadbenmadi@gmail.com`
- Password: `ALGBLOGS_Imadimad05052004@`

---

## Daily Workflow

```bash
# Deploy to staging (automatic on push)
git add .
git commit -m "your message"
git push origin staging
# → GitHub Actions builds + deploys automatically

# Deploy to production
# Go to GitHub → Pull requests → New pull request
# base: main ← compare: staging → Create → Merge
# → GitHub Actions deploys to prod automatically
```

---

## SSH Access (WSL only)

The `.pem` key lives in WSL at `~/.ssh/algblogs.pem`. If it gets deleted, recreate it:

```bash
mkdir -p ~/.ssh
cat > ~/.ssh/algblogs.pem << 'EOF'
-----BEGIN RSA PRIVATE KEY-----
MIIEpAIBAAKCAQEAwkj1fdJwb7ymNHGcM4isH9iT7tqoXYme0Y7DCRvmkkJmrsqu
gy9zWZupwsLIt+m/qOvaCDM5INC+Dq9udaDJS6C1/1a9/l6UtanbkguP1o2kjk5R
AIajw6SDLw3BjA7ye1vTeNwlcWkQbpX9fXZkE61NImgIGIru0mc988zTLekMNeJP
lGQ7lDAnSaoiX4WefCdi7d2p2b1m6VFOd9EOm2upPa0g9WaHVXopNarpSC25wPZk
D9jsE0ozk0c4iaxwzXxcVUEN/0vgclM42kQp0hGzOObqLqX9ajK4Zc4SiB7HSIiE
86eQGTSVN3/Phto2xhWT7r1igS2/bja1/GNxhQIDAQABAoIBAFkeem2C0EyQ7nR0
AMCq2rmo8QLJjh2J+S4LHG/bOoKwrsVS94X5iCH8g3xxOP0T3fSwa00DohrpZaT6
1+JhJLTqPVGpCnHaFMDX734oi4xRYMBeME3bdNdTaVF2L+f9G0F2t6Ri51IEbaMs
biDU48ca4Zz8t2n6oN4muYZR2DTgOwu0K7SF7sIFgmTAEfWWHDSA3USa2saDC9NJ
sPu9PD0s+lGRgf15YKelix0uf+/hYUR1/rX7mb2rV9xj9DsmLnob2U81imv5ERLZ
XhFmutGZ0h7RXLV/ir5BLW4cig6gA3pDDCvxQYsns1asrthwn83lAIZqEYAQUzCn
0FamcSkCgYEA6P0Wn3pPJ8GqxjmYAU5m/XcgwozY56kE8OVD3E+qAODnB8fmw0a7
pJwNUSRnzqK7MnAv+LQVlYCAnRmfy8TGtvkEEBMg7dXT+OkikXbqGmpPUiLB4DdM
eIv43Lz/60oG8hWbZvzl6cUrYuH0Rjbot2MWEndpJQTmrDd/YQq+jT8CgYEA1XlI
kVHy2a1j3+2PpSG95FtZaxvrvp59aPeFf5l6Y4eVaTet+wtxfQ4EzzAXpbR5ljyH
68JF1eyEW99ISCRfTLlRqI9SZ9oA/7RK/mUzkTMGQIRTXlmNDd71g3FEE+bkMUkl
2F1o9Ecdj+KDrANKCsjsrrCMu/of6LY9PeV6HDsCgYEA4xHGeqc5fgXB6m83Ng6z
UVRJGVMsEpsntZ+8A3ugtDp875hjzu2g800jrXFNupXe28l692iLoKkcr//JPU8K
XElVLFV4QlOjw3NzvVGn1xbFN8eoLF24qcPBR2DsCuSa4FUun7DaYntHTZfp+oSJ
SjHH0TePwgSEzFNKUcmm7QECgYEAzbYsWe1wapeN8RIKJIUZal8lEfQ7/trX2zj7
KnUJ3bOgJV6Eh7EFUg8aT1X207XQnRgDmwsBJR7ghW/rRanXNCY5LIfAT1djMwXY
ZsG7KabT1YQumnMNXFqImHujsNIFAAGPOKr7IrsNH8SWQkKBLVdlzQlQ9SwZZ7WF
2omyXFUCgYB7gWCrWrkzru4IIhcgw83u7Q1gx5XuF1VbCNqmL/YG22NIYbXG91D7
TnsOZd9RZBJCgPRAamZV+9nlmvdmmUMAwiWeXnL+58V5SwcNphsG6ztyCRy3BJkK
GPNTMWrIsUMV6qxiPi9tpf04i1VnOz9JEkBx+Ej6sT0C+9mpXihUuQ==
-----END RSA PRIVATE KEY-----
EOF
chmod 600 ~/.ssh/algblogs.pem
```

```bash
# SSH into deployer (emergency only)
ssh -i ~/.ssh/algblogs.pem ec2-user@18.199.32.158

# Prod and staging have no SSH — use SSM instead
# AWS Console → Systems Manager → Session Manager → Start session
# Or:
aws ssm start-session --target i-07128bf2eb003eeda --region eu-central-1  # prod
aws ssm start-session --target i-03b2f7b394b168f92 --region eu-central-1  # staging
```

---

## Emergency Manual Deploy (via SSM)

If GitHub Actions is broken, connect to the EC2 via SSM and run:

```bash
cd /opt/algblogs
sudo docker compose pull
sudo docker compose up -d --remove-orphans
sudo docker image prune -f
```

Check container status:

```bash
sudo docker compose ps
sudo docker logs algblogs-api-1 --tail 50
```

---

## Rollback

```bash
# Via SSM on prod EC2
sudo /opt/algblogs/rollback.sh <git-sha>
# Example: sudo /opt/algblogs/rollback.sh abc1234
```

Every deploy pushes both `:latest` and `:<git-sha>` to ECR, so any previous version is available.

---

## Terraform (re-provision from scratch)

```bash
# In AWS CloudShell (eu-central-1) or with AWS CLI configured
cd AlgBlogs/infrastructure/terraform_app
terraform init
terraform apply \
  -var="jwt_secret=$(openssl rand -hex 32)" \
  -var="admin_email=imadbenmadi@gmail.com" \
  -var="admin_password=ALGBLOGS_Imadimad05052004@" \
  -auto-approve
```

Outputs after apply:

- `app_public_ip` = prod EC2 IP
- `staging_public_ip` = staging EC2 IP
- `deployer_public_ip` = deployer EC2 IP

---

## AWS Account

- Account ID: `836763845679`
- Region: `eu-central-1` (Frankfurt)
- IAM role for GitHub Actions: `arn:aws:iam::836763845679:role/algblogs-github-actions-role`
- Terraform state bucket: `algblogs-terraform-state`
- Backup bucket: `algblogs-backups-prod`

---

## GitHub Secrets

| Secret            | Value                                                         |
| ----------------- | ------------------------------------------------------------- |
| `AWS_ROLE_ARN`    | `arn:aws:iam::836763845679:role/algblogs-github-actions-role` |
| `JWT_SECRET`      | (set — 64 char random hex)                                    |
| `ADMIN_EMAIL`     | `imadbenmadi@gmail.com`                                       |
| `ADMIN_PASSWORD`  | `ALGBLOGS_Imadimad05052004@`                                  |
| `PROD_API_URL`    | `http://3.70.93.229:8000`                                     |
| `STAGING_API_URL` | `http://54.93.178.21:8000`                                    |

---

## CloudWatch Dashboard

```
https://eu-central-1.console.aws.amazon.com/cloudwatch/home?region=eu-central-1#dashboards:name=algblogs-overview
```

---

## ECR Repositories

```
836763845679.dkr.ecr.eu-central-1.amazonaws.com/algblogs-api-prod
836763845679.dkr.ecr.eu-central-1.amazonaws.com/algblogs-users-ui-prod
836763845679.dkr.ecr.eu-central-1.amazonaws.com/algblogs-admin-dashboard-prod
```
