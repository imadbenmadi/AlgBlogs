# ─── CloudWatch Monitoring & Alerts ──────────────────────────────────────────

# SNS topic — email alerts go here
resource "aws_sns_topic" "alerts" {
  name = "${var.project_name}-alerts"
  tags = {
    Name      = "${var.project_name}-alerts"
    ManagedBy = "Terraform"
  }
}

resource "aws_sns_topic_subscription" "email" {
  topic_arn = aws_sns_topic.alerts.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

# ── Prod CloudWatch alarms ────────────────────────────────────────────────────

resource "aws_cloudwatch_metric_alarm" "prod_cpu_high" {
  alarm_name          = "${var.project_name}-prod-cpu-high"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "CPUUtilization"
  namespace           = "AWS/EC2"
  period              = 120
  statistic           = "Average"
  threshold           = 80
  alarm_description   = "Prod EC2 CPU > 80% for 4 min"
  alarm_actions       = [aws_sns_topic.alerts.arn]
  ok_actions          = [aws_sns_topic.alerts.arn]

  dimensions = {
    InstanceId = aws_instance.app.id
  }

  tags = {
    Environment = "prod"
    ManagedBy   = "Terraform"
  }
}

resource "aws_cloudwatch_metric_alarm" "prod_status_check" {
  alarm_name          = "${var.project_name}-prod-status-check"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "StatusCheckFailed"
  namespace           = "AWS/EC2"
  period              = 60
  statistic           = "Maximum"
  threshold           = 0
  alarm_description   = "Prod EC2 status check failed"
  alarm_actions       = [aws_sns_topic.alerts.arn]

  dimensions = {
    InstanceId = aws_instance.app.id
  }

  tags = {
    Environment = "prod"
    ManagedBy   = "Terraform"
  }
}

# ── Staging CloudWatch alarms ─────────────────────────────────────────────────

resource "aws_cloudwatch_metric_alarm" "staging_cpu_high" {
  alarm_name          = "${var.project_name}-staging-cpu-high"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "CPUUtilization"
  namespace           = "AWS/EC2"
  period              = 120
  statistic           = "Average"
  threshold           = 85
  alarm_description   = "Staging EC2 CPU > 85%"
  alarm_actions       = [aws_sns_topic.alerts.arn]

  dimensions = {
    InstanceId = aws_instance.app_staging.id
  }

  tags = {
    Environment = "staging"
    ManagedBy   = "Terraform"
  }
}

# ── CloudWatch Log Groups ─────────────────────────────────────────────────────

resource "aws_cloudwatch_log_group" "app" {
  name              = "/algblogs/app"
  retention_in_days = 30
  tags = {
    Environment = "prod"
    ManagedBy   = "Terraform"
  }
}

resource "aws_cloudwatch_log_group" "staging" {
  name              = "/algblogs/staging"
  retention_in_days = 14
  tags = {
    Environment = "staging"
    ManagedBy   = "Terraform"
  }
}

resource "aws_cloudwatch_log_group" "backup" {
  name              = "/algblogs/backup"
  retention_in_days = 30
  tags = {
    ManagedBy = "Terraform"
  }
}

# ── CloudWatch Dashboard ──────────────────────────────────────────────────────

resource "aws_cloudwatch_dashboard" "main" {
  dashboard_name = "${var.project_name}-overview"

  dashboard_body = jsonencode({
    widgets = [
      {
        type   = "metric"
        x      = 0
        y      = 0
        width  = 12
        height = 6
        properties = {
          title   = "Prod CPU Utilization"
          metrics = [["AWS/EC2", "CPUUtilization", "InstanceId", aws_instance.app.id]]
          period  = 60
          stat    = "Average"
          view    = "timeSeries"
        }
      },
      {
        type   = "metric"
        x      = 12
        y      = 0
        width  = 12
        height = 6
        properties = {
          title   = "Staging CPU Utilization"
          metrics = [["AWS/EC2", "CPUUtilization", "InstanceId", aws_instance.app_staging.id]]
          period  = 60
          stat    = "Average"
          view    = "timeSeries"
        }
      },
      {
        type   = "metric"
        x      = 0
        y      = 6
        width  = 12
        height = 6
        properties = {
          title   = "Prod Network In/Out"
          metrics = [
            ["AWS/EC2", "NetworkIn", "InstanceId", aws_instance.app.id],
            ["AWS/EC2", "NetworkOut", "InstanceId", aws_instance.app.id]
          ]
          period = 60
          stat   = "Average"
          view   = "timeSeries"
        }
      }
    ]
  })
}
