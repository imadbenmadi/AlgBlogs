# Professional Multi-Developer Workflow

**For**: Teams with 2+ developers deploying safely  
**Pattern**: Feature branching → PR review → Staging test → Production

---

## The Problem (Without This Workflow)

```
Developer A writes feature
    ↓
Pushes to main (only branch)
    ↓
CI runs tests
    ↓
Auto-deploys to PRODUCTION
    ↓
Feature breaks production for all users
    ↓
Everyone panics 😱
```

---

## The Solution (With This Workflow)

```
Branch Strategy:
┌──────────────────────────────────────────────────────────┐
│ main (PRODUCTION - must always work)                     │
│   ▲                                                      │
│   │ merge when ready (careful, gated)                    │
│   │                                                      │
│ develop (STAGING - test everything here first)          │
│   ▲                                                      │
│   │ merge after PR review                               │
│   │                                                      │
│ feature/my-feature (DEVELOPER - experiment safely)      │
│   ▲                                                      │
│   │ created from develop                                │
│   │                                                      │
└──────────────────────────────────────────────────────────┘

Deployment Flow:
Developer → PR → Tests → Staging → Review → Main → Production
```

---

## Step-by-Step: How A Developer Works

### 1. Start Feature Work

```bash
# Update local develop
git checkout develop
git pull origin develop

# Create feature branch
git checkout -b feature/add-trending-topics
```

**Branch naming**:

- `feature/` — new functionality
- `bugfix/` — bug fixes
- `hotfix/` — urgent prod fixes
- `docs/` — documentation only

### 2. Code Locally

```bash
# Run full stack locally
docker compose -f docker-compose.local.yml up --build

# Open http://localhost:3000 (Users UI)
# Open http://localhost:8000/docs (API)

# Make changes, test, commit
git add .
git commit -m "feat: add trending topics endpoint

- Add GET /api/trends?wilaya=algiers
- Include engagement metrics
- Add caching (5 min TTL)"
```

### 3. Push & Create PR

```bash
git push origin feature/add-trending-topics

# Go to GitHub → Pull requests → New PR
# FROM: feature/add-trending-topics
# INTO: develop (NOT main!)
```

**PR checklist** (auto-template):

```markdown
## What does this do?

Adds trending topics API endpoint

## Testing done

- [x] Tested locally with docker-compose
- [x] Ran API smoke tests
- [x] Verified response format

## Checklist

- [x] No console.log left
- [x] No hardcoded values
- [x] Tests added (if applicable)
```

### 4. GitHub Actions CI Runs

**Automatically triggers**:

```
✅ API: compile check + smoke test
✅ Users UI: npm build
✅ Admin dashboard: npm build
```

**If fails**: PR is blocked, fix code, push again

**If passes**: Green checkmark, ready for review

### 5. Code Review (Team Lead)

Reviewer checks:

- Does this solve the problem?
- Is code clean and secure?
- Are tests adequate?
- Any edge cases?

**Comment examples**:

```
"Good! One suggestion: use constants for magic numbers"
"Approved! 👍"
```

**Your response**:

- Fix issue → commit → push
- PR auto-updates, no need to request review again

### 6. Merge to Develop (Staging)

Once approved:

```bash
# On GitHub: Click "Merge pull request"
# Deploy strategy: "Create a merge commit"
```

**Automatically triggers**:

```
GitHub Actions workflow: deploy_staging.yml
    ↓
Build Docker images
    ↓
Push to ECR
    ↓
SSH to EC2-STAGING
    ↓
docker compose pull latest
    ↓
docker compose up -d
    ↓
✅ Staging environment updated
```

**Staging URL**: `https://staging.algblogs.com`

### 7. Test in Staging

**QA or developer** tests in staging environment:

```
- Full end-to-end test
- No impact to real users
- Closest to production
- Spot issues before prod
```

**If bugs found**:

```
Create new PR (feature/fix-bug)
    ↓
Merge to develop
    ↓
Test in staging again
    ↓
Repeat until happy
```

### 8. Promote to Production

When ready (after staging passes):

```bash
# On GitHub: Create PR from develop → main
# Title: "Release: v1.2.3"
# Description: "Includes trending topics endpoint"
```

**Before merging**:

- [ ] Senior dev approves
- [ ] Product manager approves
- [ ] Staging tests passed
- [ ] Deployment window approved (not during peak hours)

**Merge to main**:

```bash
# GitHub Actions: deploy_prod.yml triggers
    ↓
Same build + test steps
    ↓
Tagged version: v1.2.3
    ↓
Pushed to ECR as "v1.2.3"
    ↓
EC2-PROD pulls v1.2.3
    ↓
✅ Production updated
```

**Production URL**: `https://algblogs.com`

---

## Environment Comparison

| Aspect             | Local Dev                  | Staging                 | Production                |
| ------------------ | -------------------------- | ----------------------- | ------------------------- |
| **URL**            | localhost:3000             | staging.algblogs.com    | algblogs.com              |
| **Database**       | Local MongoDB              | MongoDB (S3 backed-up)  | MongoDB (S3 backed-up)    |
| **Users**          | Test users                 | Test users              | Real users                |
| **Data**           | Seed data                  | Staging seed            | Production data           |
| **Deploy trigger** | Manual (docker compose up) | Auto (merge to develop) | Manual approval then auto |
| **Recovery**       | Just restart local         | Restore from S3 backup  | Restore from S3 backup    |

---

## Emergency: Rollback from Bad Deploy

**Scenario**: Production is broken after deploy

```bash
# Option 1: Revert last commit (safest)
git revert <commit-hash>
git push origin main
# GitHub Actions redeploys with reverted code

# Option 2: Redeploy old version (if versioning done)
# Update docker-compose.yml version: v1.2.2
# SSM command: docker compose pull && docker compose up -d

# Option 3: Database corruption (see backup doc)
# Restore from S3: ./infrastructure/scripts/restore_mongodb.sh
```

---

## Common Scenarios

### Scenario: Hotfix for Production

**Problem**: Production bug found, can't wait for develop

```bash
git checkout main
git pull origin main
git checkout -b hotfix/fix-payment-bug

# Make fix
git commit -m "hotfix: payment validation"
git push origin hotfix/fix-payment-bug

# Create PR to main (not develop!)
# After approval:
# Merge to main → auto-deploy
# Also merge back to develop:
#   git checkout develop
#   git pull origin main
#   git push origin develop
```

### Scenario: Long-Running Feature (2 weeks)

**Problem**: Your feature takes 2 weeks, develop keeps changing

```bash
# Start from develop
git checkout -b feature/big-feature

# Weekly: sync with develop
git fetch origin
git rebase origin/develop  # Update your branch with latest
# Fix conflicts if any
git push origin feature/big-feature -f

# When done: PR to develop as normal
```

### Scenario: PR Has Conflicts

```bash
git fetch origin
git rebase origin/develop
# Fix conflicts in editor (VSCode highlights them)
git add .
git rebase --continue
git push origin feature/my-feature -f
```

---

## Git Commit Message Standard

**Format**:

```
<type>: <subject>

<body (optional)>

<footer (optional)>
```

**Types**:

- `feat:` new feature
- `fix:` bug fix
- `docs:` documentation
- `style:` formatting
- `refactor:` code restructure
- `test:` test additions
- `chore:` deps, build config

**Examples**:

```
feat: add trending topics endpoint

Add GET /api/trends API endpoint with caching
- 5 minute TTL
- Wilaya filtering support
- Engagement metrics included

Closes #42
```

```
fix: handle null engagement data in feed

API was crashing when engagement is missing.
Now returns 0 for missing values.
```

---

## Branch Protection Rules (GitHub Settings)

To enforce this workflow, enable in GitHub repo settings:

```
Settings → Branches → Branch protection rules

For "main":
✅ Require pull request reviews before merging (2 approvals)
✅ Require status checks to pass (CI must pass)
✅ Require branches to be up to date before merging
✅ Dismiss stale PR approvals when new commits pushed
✅ Include administrators in restrictions
```

For "develop":

```
✅ Require pull request reviews (1 approval)
✅ Require status checks to pass
✅ (Less strict than main)
```

---

## Benefits of This Workflow

| Benefit               | Why                                  |
| --------------------- | ------------------------------------ |
| **Safe production**   | Always test in staging first         |
| **Code quality**      | PR review catches issues early       |
| **Team coordination** | Everyone sees what's being worked on |
| **Easy rollback**     | Version tracking + backup strategy   |
| **Clear history**     | Commit messages explain why          |
| **Knowledge sharing** | Reviewers learn from changes         |
| **Scalability**       | Works with 2 devs or 20 devs         |

---

## What the Professor Sees

✅ Professional multi-dev workflow  
✅ Staging environment (test before prod)  
✅ Code review process (quality gate)  
✅ Automated deployment (no manual SSH)  
✅ Versioning (v1.2.3 tags)  
✅ Clear documentation

**Grade impact**: High marks for "demonstrate professional DevOps"

---

## Next: Real Domain & HTTPS

See `03_deployment_domain_costs.md` to make users actually visit your app!
