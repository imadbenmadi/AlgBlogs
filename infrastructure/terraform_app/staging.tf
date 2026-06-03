# ─── Staging Environment ──────────────────────────────────────────────────────
# Separate EC2 for staging — same AMI as prod, smaller instance type (t3.micro)
# Shares ECR repos with prod but pulls :staging tagged images.

locals {
  staging_api_image             = "${aws_ecr_repository.api.repository_url}:staging"
  staging_users_ui_image        = "${aws_ecr_repository.users_ui.repository_url}:staging"
  staging_admin_dashboard_image = "${aws_ecr_repository.admin_dashboard.repository_url}:staging"

  staging_user_data = templatefile("${path.module}/userdata.sh.tmpl", {
    aws_region            = var.aws_region
    api_image             = local.staging_api_image
    users_ui_image        = local.staging_users_ui_image
    admin_dashboard_image = local.staging_admin_dashboard_image
    backup_bucket         = aws_s3_bucket.backups.bucket
    jwt_secret            = var.staging_jwt_secret
    admin_email           = var.staging_admin_email
    admin_password        = var.staging_admin_password
  })
}

resource "aws_security_group" "staging" {
  name        = "${var.project_name}-staging-sg"
  description = "AlgBlogs staging SG"
  vpc_id      = data.aws_vpc.default.id

  ingress {
    description = "HTTP"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "API"
    from_port   = 8000
    to_port     = 8000
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "Admin dashboard"
    from_port   = 3001
    to_port     = 3001
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name        = "${var.project_name}-staging-sg"
    Environment = "staging"
    ManagedBy   = "Terraform"
  }
}

resource "aws_iam_role" "ec2_staging" {
  name = "${var.project_name}-ec2-role-staging"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "ssm_staging" {
  role       = aws_iam_role.ec2_staging.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_role_policy" "ecr_pull_staging" {
  name = "${var.project_name}-ecr-pull-staging"
  role = aws_iam_role.ec2_staging.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "ecr:GetAuthorizationToken",
        "ecr:BatchCheckLayerAvailability",
        "ecr:GetDownloadUrlForLayer",
        "ecr:BatchGetImage"
      ]
      Resource = "*"
    }]
  })
}

resource "aws_iam_role_policy" "s3_backup_staging" {
  name = "${var.project_name}-s3-backup-staging"
  role = aws_iam_role.ec2_staging.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "s3:GetObject",
        "s3:ListBucket"
      ]
      Resource = [
        aws_s3_bucket.backups.arn,
        "${aws_s3_bucket.backups.arn}/*"
      ]
    }]
  })
}

resource "aws_iam_instance_profile" "ec2_staging" {
  name = "${var.project_name}-ec2-profile-staging"
  role = aws_iam_role.ec2_staging.name
}

resource "aws_instance" "app_staging" {
  ami                         = data.aws_ami.al2023.id
  instance_type               = "t3.micro"
  subnet_id                   = element(data.aws_subnets.default.ids, 0)
  vpc_security_group_ids      = [aws_security_group.staging.id]
  iam_instance_profile        = aws_iam_instance_profile.ec2_staging.name
  associate_public_ip_address = true

  user_data = local.staging_user_data

  tags = {
    Name        = "${var.project_name}-app-staging"
    Environment = "staging"
    ManagedBy   = "Terraform"
  }
}

resource "aws_eip" "app_staging" {
  domain   = "vpc"
  instance = aws_instance.app_staging.id

  tags = {
    Name        = "${var.project_name}-eip-staging"
    Environment = "staging"
    ManagedBy   = "Terraform"
  }
}
