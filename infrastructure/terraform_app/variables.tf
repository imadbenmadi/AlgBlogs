variable "aws_region" {
  type        = string
  description = "AWS region"
  default     = "eu-central-1"
}

variable "project_name" {
  type        = string
  description = "Project prefix for resource naming"
  default     = "algblogs"
}

variable "environment" {
  type        = string
  description = "Environment name (prod)"
  default     = "prod"
}

variable "instance_type" {
  type        = string
  description = "EC2 instance type for prod"
  default     = "t3.small"
}

# ── Prod secrets ──────────────────────────────────────────────────────────────
variable "jwt_secret" {
  type        = string
  description = "JWT secret for prod API"
  sensitive   = true
}

variable "admin_email" {
  type        = string
  description = "Admin email for prod API"
}

variable "admin_password" {
  type        = string
  description = "Admin password for prod API"
  sensitive   = true
}

# ── Staging secrets ───────────────────────────────────────────────────────────
variable "staging_jwt_secret" {
  type        = string
  description = "JWT secret for staging API"
  sensitive   = true
  default     = "staging_jwt_secret_change_me"
}

variable "staging_admin_email" {
  type        = string
  description = "Admin email for staging API"
  default     = "admin@staging.algblogs.com"
}

variable "staging_admin_password" {
  type        = string
  description = "Admin password for staging API"
  sensitive   = true
  default     = "staging_admin_password"
}

# ── Deployer ──────────────────────────────────────────────────────────────────
variable "deployer_key_name" {
  type        = string
  description = "EC2 key pair name for SSH access to deployer (must exist in AWS)"
  default     = "algblogs"
}

# ── Alerts ────────────────────────────────────────────────────────────────────
variable "alert_email" {
  type        = string
  description = "Email address to receive CloudWatch alarm notifications"
  default     = "imadbenmadi@gmail.com"
}

