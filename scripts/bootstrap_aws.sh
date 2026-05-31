#!/bin/bash
# =============================================================================
# AlgBlogs — One-time AWS bootstrap
# Run this ONCE before the first `terraform apply` and before setting up
# GitHub Actions. It creates the S3 state bucket and the OIDC trust so that
# GitHub Actions can authenticate to AWS without storing long-lived keys.
#
# Prerequisites:
#   - AWS CLI configured with admin credentials (aws configure)
#   - jq installed (brew install jq / apt install jq)
#
# Usage:
#   chmod +x scripts/bootstrap_aws.sh
#   ./scripts/bootstrap_aws.sh
# =============================================================================

set -euo pipefail

AWS_REGION="eu-central-1"
GITHUB_ORG="imadbenmadi"
GITHUB_REPO="AlgBlogs"
STATE_BUCKET="algblogs-terraform-state"
ROLE_NAME="algblogs-github-actions-role"
PROJECT="algblogs"

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "Account ID: $ACCOUNT_ID"
echo "Region:     $AWS_REGION"
echo "Repo:       $GITHUB_ORG/$GITHUB_REPO"
echo ""

# ─── 1. S3 Terraform state bucket ────────────────────────────────────────────
echo "[1/4] Creating S3 state bucket: $STATE_BUCKET"
if aws s3api head-bucket --bucket "$STATE_BUCKET" 2>/dev/null; then
  echo "      Bucket already exists — skipping"
else
  aws s3api create-bucket \
    --bucket "$STATE_BUCKET" \
    --region "$AWS_REGION" \
    --create-bucket-configuration LocationConstraint="$AWS_REGION"
  echo "      Created"
fi

aws s3api put-bucket-versioning \
  --bucket "$STATE_BUCKET" \
  --versioning-configuration Status=Enabled

aws s3api put-public-access-block \
  --bucket "$STATE_BUCKET" \
  --public-access-block-configuration \
    BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

echo "      Versioning + public-block enabled"

# ─── 2. GitHub OIDC identity provider ────────────────────────────────────────
echo "[2/4] Setting up GitHub Actions OIDC provider"
OIDC_URL="https://token.actions.githubusercontent.com"
OIDC_ARN="arn:aws:iam::${ACCOUNT_ID}:oidc-provider/token.actions.githubusercontent.com"

if aws iam get-open-id-connect-provider --open-id-connect-provider-arn "$OIDC_ARN" 2>/dev/null; then
  echo "      OIDC provider already exists — skipping"
else
  aws iam create-open-id-connect-provider \
    --url "$OIDC_URL" \
    --client-id-list sts.amazonaws.com \
    --thumbprint-list 6938fd4d98bab03faadb97b34396831e3780aea1
  echo "      OIDC provider created"
fi

# ─── 3. IAM role for GitHub Actions ──────────────────────────────────────────
echo "[3/4] Creating IAM role: $ROLE_NAME"

TRUST_POLICY=$(cat <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::${ACCOUNT_ID}:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
        },
        "StringLike": {
          "token.actions.githubusercontent.com:sub": "repo:${GITHUB_ORG}/${GITHUB_REPO}:*"
        }
      }
    }
  ]
}
EOF
)

if aws iam get-role --role-name "$ROLE_NAME" 2>/dev/null; then
  echo "      Role already exists — updating trust policy"
  aws iam update-assume-role-policy \
    --role-name "$ROLE_NAME" \
    --policy-document "$TRUST_POLICY"
else
  aws iam create-role \
    --role-name "$ROLE_NAME" \
    --assume-role-policy-document "$TRUST_POLICY" \
    --description "Used by GitHub Actions to deploy AlgBlogs to AWS"
  echo "      Role created"
fi

# Attach policies
echo "      Attaching policies..."
aws iam attach-role-policy --role-name "$ROLE_NAME" --policy-arn arn:aws:iam::aws:policy/AmazonEC2FullAccess
aws iam attach-role-policy --role-name "$ROLE_NAME" --policy-arn arn:aws:iam::aws:policy/AmazonECRFullAccess
aws iam attach-role-policy --role-name "$ROLE_NAME" --policy-arn arn:aws:iam::aws:policy/IAMFullAccess
aws iam attach-role-policy --role-name "$ROLE_NAME" --policy-arn arn:aws:iam::aws:policy/AmazonSSMFullAccess
aws iam attach-role-policy --role-name "$ROLE_NAME" --policy-arn arn:aws:iam::aws:policy/AmazonS3FullAccess

ROLE_ARN="arn:aws:iam::${ACCOUNT_ID}:role/${ROLE_NAME}"
echo "      Role ARN: $ROLE_ARN"

# ─── 4. Print GitHub secrets to set ──────────────────────────────────────────
echo ""
echo "[4/4] Done! Now set these GitHub repository secrets:"
echo "      (Settings → Secrets and variables → Actions → New repository secret)"
echo ""
echo "  AWS_ROLE_ARN     = $ROLE_ARN"
echo "  JWT_SECRET       = <generate a strong random string>"
echo "  ADMIN_EMAIL      = <your admin email>"
echo "  ADMIN_PASSWORD   = <your admin password>"
echo ""
echo "After setting secrets, push any commit to main to trigger your first deploy."
