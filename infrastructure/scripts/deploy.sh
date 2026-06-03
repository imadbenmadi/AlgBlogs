#!/bin/bash
# AlgBlogs deployer script — runs on the deployer EC2 or locally.
# Tells the target EC2 to pull latest images and restart services via SSM.
#
# Usage (on deployer EC2):
#   ./deploy.sh prod       → deploy :latest images to prod
#   ./deploy.sh staging    → deploy :staging images to staging
#
# Or called from GitHub Actions via SSM send-command.
set -euo pipefail

ENV=${1:-}
if [ -z "$ENV" ] || { [ "$ENV" != "prod" ] && [ "$ENV" != "staging" ]; }; then
  echo "Usage: $0 prod|staging"
  exit 1
fi

REGION=$(curl -s http://169.254.169.254/latest/meta-data/placement/region 2>/dev/null \
  || echo "eu-central-1")
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
ECR_BASE="${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com"

# Determine image tags and compose file location
if [ "$ENV" = "prod" ]; then
  TAG="latest"
  echo "→ Deploying to PRODUCTION (tag: :latest)"
  echo "   ⚠  Production deploy. Double-check you're on the right branch."
elif [ "$ENV" = "staging" ]; then
  TAG="staging"
  echo "→ Deploying to STAGING (tag: :staging)"
fi

cd /opt/algblogs

# Login to ECR
aws ecr get-login-password --region "${REGION}" \
  | docker login --username AWS --password-stdin "${ECR_BASE}"

# Update image tags in compose file
sed -i "s|${ECR_BASE}/algblogs-api-prod:.*|${ECR_BASE}/algblogs-api-prod:${TAG}|g"                     docker-compose.yml
sed -i "s|${ECR_BASE}/algblogs-users-ui-prod:.*|${ECR_BASE}/algblogs-users-ui-prod:${TAG}|g"           docker-compose.yml
sed -i "s|${ECR_BASE}/algblogs-admin-dashboard-prod:.*|${ECR_BASE}/algblogs-admin-dashboard-prod:${TAG}|g" docker-compose.yml

# Pull latest images
docker compose pull

# Restart services (zero-downtime for stateless services)
docker compose up -d --remove-orphans

# Remove old dangling images
docker image prune -f

echo ""
echo "DEPLOY_OK env=${ENV} tag=${TAG} at $(date -u +%Y-%m-%dT%H:%M:%SZ)"
