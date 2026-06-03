output "app_instance_id" {
  description = "Prod EC2 instance id"
  value       = aws_instance.app.id
}

output "app_public_ip" {
  description = "Prod Elastic IP"
  value       = aws_eip.app.public_ip
}

output "staging_instance_id" {
  description = "Staging EC2 instance id"
  value       = aws_instance.app_staging.id
}

output "staging_public_ip" {
  description = "Staging Elastic IP"
  value       = aws_eip.app_staging.public_ip
}

output "deployer_instance_id" {
  description = "Deployer EC2 instance id"
  value       = aws_instance.deployer.id
}

output "deployer_public_ip" {
  description = "Deployer Elastic IP (SSH target)"
  value       = aws_eip.deployer.public_ip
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

output "cloudwatch_dashboard_url" {
  description = "Link to CloudWatch dashboard"
  value       = "https://eu-central-1.console.aws.amazon.com/cloudwatch/home?region=eu-central-1#dashboards:name=${var.project_name}-overview"
}

