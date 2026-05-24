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
  description = "Environment name (dev/staging/prod)"
  default     = "prod"
}

variable "instance_type" {
  type        = string
  description = "EC2 instance type"
  default     = "t3.small"
}

variable "jwt_secret" {
  type        = string
  description = "JWT secret for the API"
  sensitive   = true
}

variable "admin_email" {
  type        = string
  description = "Admin email for the API"
}

variable "admin_password" {
  type        = string
  description = "Admin password for the API"
  sensitive   = true
}
