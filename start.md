aws s3api create-bucket `
  --bucket algblogs-terraform-state `
  --region eu-central-1 `
  --create-bucket-configuration LocationConstraint=eu-central-1

aws s3api put-bucket-versioning `
  --bucket algblogs-terraform-state `
  --versioning-configuration Status=Enabled

aws s3api put-bucket-encryption `
  --bucket algblogs-terraform-state `
  --server-side-encryption-configuration '{\"Rules\":[{\"ApplyServerSideEncryptionByDefault\":{\"SSEAlgorithm\":\"AES256\"}}]}'

aws s3api put-public-access-block `
  --bucket algblogs-terraform-state `
  --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

aws dynamodb create-table `
  --table-name algblogs-terraform-locks `
  --attribute-definitions AttributeName=LockID,AttributeType=S `
  --key-schema AttributeName=LockID,KeyType=HASH `
  --billing-mode PAY_PER_REQUEST `
  --region eu-central-1



  deleted variables 
  variable "aws_region" {
  description = "AWS region for resources"
  type        = string
  default     = "eu-central-1"
}

variable "environment" {
  description = "Environment name (prod, staging, dev)"
  type        = string
  default     = "prod"
}

variable "project_name" {
  description = "Project name prefix"
  type        = string
  default     = "algblogs"
}