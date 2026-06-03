# ─── Deployer EC2 ─────────────────────────────────────────────────────────────
# One small EC2 that can SSH into prod/staging and trigger deploys.
# Also accessible manually:
#   ssh -i ~/.ssh/algblogs.pem ec2-user@<deployer_ip>
#   cd projects/AlgBlogs && ./deploy.sh prod|staging

resource "aws_security_group" "deployer" {
  name        = "${var.project_name}-deployer-sg"
  description = "AlgBlogs deployer SG — SSH + outbound only"
  vpc_id      = data.aws_vpc.default.id

  ingress {
    description = "SSH (restrict to your IP in production)"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]   # tighten this to your office/VPN IP in prod
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name        = "${var.project_name}-deployer-sg"
    Environment = "deployer"
    ManagedBy   = "Terraform"
  }
}

resource "aws_iam_role" "deployer" {
  name = "${var.project_name}-deployer-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "deployer_ssm" {
  role       = aws_iam_role.deployer.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_role_policy" "deployer_ssm_send" {
  name = "${var.project_name}-deployer-ssm-send"
  role = aws_iam_role.deployer.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        # Can trigger SSM commands on prod and staging EC2
        Effect = "Allow"
        Action = [
          "ssm:SendCommand",
          "ssm:GetCommandInvocation",
          "ssm:ListCommandInvocations"
        ]
        Resource = [
          "arn:aws:ssm:${var.aws_region}::document/AWS-RunShellScript",
          aws_instance.app.arn,
          aws_instance.app_staging.arn
        ]
      },
      {
        # Can pull/read ECR
        Effect = "Allow"
        Action = [
          "ecr:GetAuthorizationToken",
          "ecr:BatchGetImage",
          "ecr:GetDownloadUrlForLayer"
        ]
        Resource = "*"
      },
      {
        # Can push to ECR (for manual builds from deployer)
        Effect = "Allow"
        Action = [
          "ecr:BatchCheckLayerAvailability",
          "ecr:CompleteLayerUpload",
          "ecr:InitiateLayerUpload",
          "ecr:PutImage",
          "ecr:UploadLayerPart"
        ]
        Resource = [
          aws_ecr_repository.api.arn,
          aws_ecr_repository.users_ui.arn,
          aws_ecr_repository.admin_dashboard.arn
        ]
      },
      {
        # Read backups from S3 (for manual restores)
        Effect = "Allow"
        Action = ["s3:GetObject", "s3:ListBucket"]
        Resource = [
          aws_s3_bucket.backups.arn,
          "${aws_s3_bucket.backups.arn}/*"
        ]
      }
    ]
  })
}

resource "aws_iam_instance_profile" "deployer" {
  name = "${var.project_name}-deployer-profile"
  role = aws_iam_role.deployer.name
}

resource "aws_instance" "deployer" {
  ami                         = data.aws_ami.al2023.id
  instance_type               = "t3.micro"
  subnet_id                   = element(data.aws_subnets.default.ids, 0)
  vpc_security_group_ids      = [aws_security_group.deployer.id]
  iam_instance_profile        = aws_iam_instance_profile.deployer.name
  associate_public_ip_address = true
  key_name                    = var.deployer_key_name

  user_data = <<-USERDATA
    #!/bin/bash
    set -euo pipefail
    dnf -y update
    dnf -y install docker git awscli curl

    systemctl enable docker
    systemctl start docker
    usermod -aG docker ec2-user

    # Docker Compose plugin
    mkdir -p /usr/local/lib/docker/cli-plugins
    curl -L "https://github.com/docker/compose/releases/download/v2.29.2/docker-compose-linux-x86_64" \
      -o /usr/local/lib/docker/cli-plugins/docker-compose
    chmod +x /usr/local/lib/docker/cli-plugins/docker-compose

    # Clone the repo for manual deploys
    mkdir -p /home/ec2-user/projects
    cd /home/ec2-user/projects
    git clone https://github.com/imadbenmadi/AlgBlogs.git || true
    chown -R ec2-user:ec2-user /home/ec2-user/projects
  USERDATA

  tags = {
    Name        = "${var.project_name}-deployer"
    Environment = "deployer"
    ManagedBy   = "Terraform"
  }
}

resource "aws_eip" "deployer" {
  domain   = "vpc"
  instance = aws_instance.deployer.id

  tags = {
    Name        = "${var.project_name}-deployer-eip"
    Environment = "deployer"
    ManagedBy   = "Terraform"
  }
}
