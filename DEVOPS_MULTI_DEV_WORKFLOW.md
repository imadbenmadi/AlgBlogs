# DevOps: Multi-Developer Deployment Workflow

**Platform**: AlgBlogs  
**Deployment Strategy**: Feature Branch + Staging + Production  
**Team Role**: Any developer

---

## Overview

```
Your Code → GitHub Branch → PR (CI tests) → Staging Env → Approval → Production Env
```

This ensures:

- ✅ No broken code in production
- ✅ All changes tested before going live
- ✅ Code reviewed by team
- ✅ Easy rollback if needed

---

## Step-by-Step Workflow

### 1️⃣ START WORK (Developer)

```bash
# Update your local main branch
git checkout main
git pull origin main

# Create feature branch (always from main)
git checkout -b feature/add-user-moderation
# or: feature/fix-feed-ranking
# or: feature/api-pagination-improvement
# Name pattern: feature/what-you-built
```

**Branch naming convention:**

- `feature/` — new functionality
- `bugfix/` — bug fixes
- `hotfix/` — urgent production fixes
- `chore/` — refactoring, deps, docs

### 2️⃣ CODE & TEST LOCALLY (Developer)

```bash
# Start local stack (MongoDB + API + UIs)
docker compose -f docker-compose.local.yml up --build

# Or individual services:
cd api && pip install -r requirements.txt && uvicorn main:app --reload
cd users_ui && npm ci && npm run dev      # port 3000
cd admin_dashboard && npm ci && npm run dev  # port 3001

# Test your changes
# - API: http://localhost:8000/docs
# - Users UI: http://localhost:3000
# - Admin: http://localhost:3001
# - Smoke test: python api/openapi_sweep_test.py
```

### 3️⃣ COMMIT & PUSH (Developer)

```bash
# Check what changed
git status

# Stage changes
git add .

# Write clear commit message
git commit -m "feat: add user moderation endpoint for admins

- Add POST /api/admin/moderation/{post_id}/block
- Add moderation audit logging
- Return 403 if user not admin"

# Push to GitHub
git push origin feature/add-user-moderation
```

**Commit message format:**

```
<type>: <subject>

<body>

Closes #123
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

### 4️⃣ CREATE PULL REQUEST (Developer)

Go to GitHub → **Pull requests** → **New Pull Request**

**From**: `feature/add-user-moderation`  
**To**: `develop` (staging environment)

**PR Template** (GitHub auto-fills):

```markdown
## Description

What does this PR do?

## Type of Change

- [ ] Bug fix
- [x] New feature
- [ ] Breaking change

## Testing

How did you test this?

- [ ] Tested locally with docker-compose
- [ ] Ran API smoke tests
- [ ] Manual testing on http://localhost:3000

## Checklist

- [x] Code follows style guidelines
- [x] Tests added/updated
- [x] Documentation updated
- [x] No console.log/print statements left
```

**What happens next:**

- GitHub Actions **CI** runs automatically:
    - ✅ API: compile check + smoke test
    - ✅ Users UI: npm build
    - ✅ Admin dashboard: npm build
    - If any fails: ❌ PR is blocked

### 5️⃣ CODE REVIEW (Team Lead / Senior Dev)

Reviewers check:

- Code quality
- No security issues
- Tests are adequate
- Documentation is clear

**Review feedback:**

```
Suggestion: Use constants for magic numbers
```

**Your response:**

- Fix the issue → push update → PR auto-updates
- Re-request review

**Once approved:** Move to next step.

### 6️⃣ DEPLOY TO STAGING (Automatic)

When you **merge PR to `develop`**:

```bash
# GitHub Actions auto-triggers
# Workflow: .github/workflows/deploy_staging.yml
```

**What happens:**

1. Docker builds API + UIs
2. Pushes to ECR
3. SSM command on `EC2-STAGING` restarts containers
4. `http://staging.algblogs.com` gets updated

**Testing in staging:**

```
You (or QA) test on: http://staging.algblogs.com
- Full end-to-end test
- No impact to live users
- Close to production environment
```

### 7️⃣ PROMOTE TO PRODUCTION (Manual Approval)

When ready (after staging tests pass):

**Create PR from `develop` → `main`**

```bash
# On GitHub, click "New Pull Request"
# From: develop
# To: main
# Title: "Release: v1.2.3"
```

**What needs approval:**

- Tech lead reviews
- Product manager approves
- At least 1 approval required

**Merge to main:**

```bash
# GitHub Actions auto-triggers
# Workflow: .github/workflows/deploy_prod.yml
```

**What happens:**

1. Docker builds (same as staging)
2. Pushes to ECR (tagged as `v1.2.3`)
3. SSM command on `EC2-PROD` restarts containers
4. `http://algblogs.com` (live) gets updated

**Post-deploy checks:**

```bash
# Verify live app
curl https://algblogs.com/health
# Should return: {"status": "healthy"}

# Check logs in CloudWatch
aws logs tail /aws/ec2/algblogs-prod --follow
```

### 8️⃣ ROLLBACK (If Something Breaks)

**If production is broken:**

```bash
# Option 1: Revert the last commit
git revert <commit-hash>
git push origin main
# GitHub Actions redeploys with old version

# Option 2: Use versioned image tag
# (See VERSIONING section below)
docker pull 123456789.dkr.ecr.eu-central-1.amazonaws.com/algblogs-api-prod:v1.2.2
# Update docker-compose, restart
```

---

## Environment Comparison

| Aspect       | Local Dev       | Staging                | Production             |
| ------------ | --------------- | ---------------------- | ---------------------- |
| **Server**   | Your laptop     | EC2 (staging)          | EC2 (production)       |
| **Database** | MongoDB (local) | MongoDB (S3 backed-up) | MongoDB (S3 backed-up) |
| **URL**      | localhost:3000  | staging.algblogs.com   | algblogs.com           |
| **Users**    | Test users only | Test users             | Real users             |
| **Data**     | Seed data       | Staging seed data      | Production data        |
| **Secrets**  | Local .env      | AWS Secrets Manager    | AWS Secrets Manager    |
| **Logs**     | Docker logs     | CloudWatch             | CloudWatch             |

---

## Common Scenarios

### Scenario 1: I need to update an urgent bug in production

```bash
git checkout main
git pull origin main
git checkout -b hotfix/fix-payment-bug

# Make fix
# Commit & push
# Create PR to main (not to develop)
# After approval & merge:
# - Auto-deploys to prod
# - Also merge main back to develop:
#   git checkout develop
#   git pull origin main
#   git push origin develop
```

### Scenario 2: My PR has conflicts with another PR

```bash
git fetch origin
git rebase origin/develop
# Fix conflicts in editor
git add .
git rebase --continue
git push origin feature/my-feature -f
```

### Scenario 3: I want to test something before opening a PR

```bash
# Push your branch without PR
git push origin feature/experimental

# Ask team to manually check:
# docker pull from ECR tag "feature-experimental"
# Or wait for CI to at least validate syntax
```

### Scenario 4: Need to restore from backup

```bash
# List available backups
aws s3 ls s3://algblogs-mongodb-backups/ --region eu-central-1

# Restore (stops live database!)
./infrastructure/scripts/restore_mongodb.sh mongodb_20260601_020000.tar.gz

# Verify
docker exec mongo mongosh algblogs --eval "db.posts.countDocuments()"
```

---

## Automation & CI/CD

### GitHub Actions Workflows

| Workflow             | Trigger            | Action                | Deploys To            |
| -------------------- | ------------------ | --------------------- | --------------------- |
| `ci.yml`             | Any PR / push      | Build + test          | None (just validates) |
| `deploy_staging.yml` | Merge to `develop` | Build + push + deploy | EC2-STAGING           |
| `deploy_prod.yml`    | Merge to `main`    | Build + push + deploy | EC2-PROD              |
| `backup.yml`         | Daily 2 AM UTC     | MongoDB → S3          | S3 bucket             |

### How to monitor deployments

```bash
# Watch GitHub Actions
# Go to: GitHub → Actions → Select workflow → Watch logs

# Watch EC2 logs in real-time
aws logs tail /aws/ec2/algblogs-prod --follow

# SSH to EC2 (if needed)
aws ssm start-session --target i-0123456789abcdef0 --region eu-central-1

# Inside EC2:
docker compose logs -f api      # API logs
docker compose logs -f users_ui # Frontend logs
```

---

## Best Practices

### ✅ DO:

- ✅ Always create PRs (even for small changes)
- ✅ Write clear commit messages
- ✅ Test locally before pushing
- ✅ Ask for review before merging
- ✅ Keep branches short-lived (< 1 week)
- ✅ Keep develop = always deployable to staging
- ✅ Keep main = always safe for production

### ❌ DON'T:

- ❌ Push directly to main (use PR)
- ❌ Merge without CI passing
- ❌ Deploy to prod during business hours without notice
- ❌ Skip code review
- ❌ Leave console.log/print in production code
- ❌ Commit secrets (use GitHub Secrets)

---

## Emergency Procedures

### 🔴 Production is down!

1. **Declare incident**: Slack #incidents
2. **Investigate**:
    ```bash
    aws ssm start-session --target i-prod-instance-id
    docker compose logs api
    docker compose ps
    ```
3. **Quick fixes**:
    ```bash
    docker compose restart api    # Restart crashed container
    docker compose pull           # Pull latest images
    docker compose up -d          # Restart all
    ```
4. **If still broken**:
    ```bash
    # Revert last commit
    git revert HEAD
    git push origin main
    # Wait for auto-deploy (~5 min)
    ```
5. **Post-incident**:
    - [ ] Create issue: "Post-mortem: what went wrong"
    - [ ] Add monitoring alert to prevent next time
    - [ ] Update docs if process changed

---

## Questions?

- **CI pipeline failing?** → Check GitHub Actions logs
- **Deploy taking too long?** → Check EC2 disk space (`df -h`)
- **Database corrupt?** → Restore from S3 backup
- **Need to rollback?** → See rollback section above
- **Team needs access?** → Add to GitHub org + AWS IAM role
