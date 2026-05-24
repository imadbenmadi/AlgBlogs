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
