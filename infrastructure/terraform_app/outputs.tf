output "app_instance_id" {
  description = "EC2 instance id"
  value       = aws_instance.app.id
}

output "app_public_ip" {
  description = "Elastic IP"
  value       = aws_eip.app.public_ip
}

output "api_ecr_repo" {
  description = "ECR repository URL for API"
  value       = aws_ecr_repository.api.repository_url
}

output "users_ui_ecr_repo" {
  description = "ECR repository URL for users_ui"
  value       = aws_ecr_repository.users_ui.repository_url
}

output "admin_dashboard_ecr_repo" {
  description = "ECR repository URL for admin_dashboard"
  value       = aws_ecr_repository.admin_dashboard.repository_url
}

output "backup_bucket" {
  description = "S3 bucket for MongoDB backups"
  value       = aws_s3_bucket.backups.bucket
}
