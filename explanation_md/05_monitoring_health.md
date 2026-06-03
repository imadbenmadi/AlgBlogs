# Health Checks & Monitoring

**Problem**: App fails silently, nobody knows until users complain  
**Solution**: Docker healthchecks + CloudWatch alarms + SNS notifications  
**Result**: Know instantly if something breaks

---

## The Problem

**Current scenario**:

```
API container crashes
    ↓
Nobody notices
    ↓
Users see errors for hours
    ↓
Finally someone checks logs
    ↓
"Why didn't anyone tell me?!"
```

---

## Solution: Three-Layer Monitoring

```
Layer 1: Docker Healthcheck
┌─────────────────────────────────────────┐
│ Every 30 seconds: /health endpoint      │
│ If fails 2 times: Container restarts    │
│ Keep app running automatically          │
└─────────────────────────────────────────┘
                    ↓
Layer 2: CloudWatch Alarms
┌─────────────────────────────────────────┐
│ Monitor EC2 CPU, memory, disk, network  │
│ Alert if thresholds exceeded            │
│ Track application logs                  │
└─────────────────────────────────────────┘
                    ↓
Layer 3: SNS Notifications
┌─────────────────────────────────────────┐
│ Send email alerts when alarms trigger   │
│ You get notification in your inbox       │
│ React immediately                       │
└─────────────────────────────────────────┘
```

---

## Step 1: Docker Healthcheck

**File**: `docker-compose.yml`

Add to each service:

```yaml
services:
    api:
        image: algblogs-api:latest
        ports:
            - '8000:8000'
        healthcheck:
            test: ['CMD', 'curl', '-f', 'http://localhost:8000/health']
            interval: 30s # Check every 30 seconds
            timeout: 10s # Wait max 10 seconds for response
            retries: 2 # Restart if fails 2 times
            start_period: 10s # Grace period on startup
        restart: unless-stopped # Auto-restart if exits
        environment:
            - ALGBLOGS_ENV=production
            - ALGBLOGS_AUTH_STORE=mongo
            - ALGBLOGS_MONGO_URI=mongodb://mongo:27017
            - JWT_SECRET=${JWT_SECRET}

    users_ui:
        image: algblogs-users-ui:latest
        ports:
            - '3000:3000'
        healthcheck:
            test: ['CMD', 'curl', '-f', 'http://localhost:3000']
            interval: 30s
            timeout: 10s
            retries: 2
            start_period: 10s
        restart: unless-stopped

    admin_dashboard:
        image: algblogs-admin-dashboard:latest
        ports:
            - '3001:3001'
        healthcheck:
            test: ['CMD', 'curl', '-f', 'http://localhost:3001']
            interval: 30s
            timeout: 10s
            retries: 2
            start_period: 10s
        restart: unless-stopped

    mongo:
        image: mongo:7
        ports:
            - '27017:27017'
        healthcheck:
            test: ['CMD', 'mongosh', '--eval', "db.adminCommand('ping')"]
            interval: 30s
            timeout: 10s
            retries: 2
        restart: unless-stopped
        volumes:
            - mongo_data:/data/db

volumes:
    mongo_data:
```

**Test locally**:

```bash
docker compose up

# In another terminal:
docker compose ps
# Should show "healthy" for each service

# Force container to fail:
docker exec $(docker ps -q -f "name=api") kill 1

# Wait 30 seconds:
docker compose ps
# Should auto-restart, show "healthy" again
```

✅ **Auto-recovery working!**

---

## Step 2: CloudWatch Logs Agent

**Why**: Centralized logs, searchable, alerting

**On EC2** (via userdata or manually):

```bash
#!/bin/bash
# Install CloudWatch Logs Agent

sudo yum install -y amazon-cloudwatch-agent

# Create config
sudo tee /opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json > /dev/null <<EOF
{
  "logs": {
    "logs_collected": {
      "files": {
        "collect_list": [
          {
            "file_path": "/var/log/docker.log",
            "log_group_name": "/aws/ec2/algblogs-prod",
            "log_stream_name": "docker-logs"
          },
          {
            "file_path": "/var/log/syslog",
            "log_group_name": "/aws/ec2/algblogs-prod",
            "log_stream_name": "syslog"
          }
        ]
      }
    }
  },
  "metrics": {
    "metrics_collected": {
      "cpu": {
        "measurement": [
          {"name": "cpu_usage_idle"},
          {"name": "cpu_usage_iowait"}
        ],
        "metrics_collection_interval": 60,
        "resources": ["*"]
      },
      "mem": {
        "measurement": [
          {"name": "mem_used_percent"}
        ],
        "metrics_collection_interval": 60
      },
      "disk": {
        "measurement": [
          {"name": "used_percent"}
        ],
        "metrics_collection_interval": 60,
        "resources": ["/"]
      }
    }
  }
}
EOF

# Start agent
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl \
  -a fetch-config \
  -m ec2 \
  -s \
  -c file:/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json
```

**Verify**:

```bash
aws logs describe-log-groups --region eu-central-1
# Should show: /aws/ec2/algblogs-prod

aws logs describe-log-streams \
  --log-group-name /aws/ec2/algblogs-prod \
  --region eu-central-1
```

---

## Step 3: CloudWatch Alarms

**File**: `infrastructure/terraform_app/monitoring.tf` (CREATE NEW)

```hcl
# SNS topic for alerts
resource "aws_sns_topic" "algblogs_alerts" {
  name = "algblogs-alerts"

  tags = {
    Name = "AlgBlogs Alerts"
  }
}

# Email subscription (YOU get notified)
resource "aws_sns_topic_subscription" "email" {
  topic_arn = aws_sns_topic.algblogs_alerts.arn
  protocol  = "email"
  endpoint  = var.alert_email  # Add this to variables.tf
}

# Alarm: High CPU usage (> 80%)
resource "aws_cloudwatch_metric_alarm" "cpu_high" {
  alarm_name          = "algblogs-cpu-high"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "CPUUtilization"
  namespace           = "AWS/EC2"
  period              = "60"
  statistic           = "Average"
  threshold           = "80"
  alarm_actions       = [aws_sns_topic.algblogs_alerts.arn]
  dimensions = {
    InstanceId = aws_instance.app.id
  }
}

# Alarm: High memory usage (> 85%)
resource "aws_cloudwatch_metric_alarm" "memory_high" {
  alarm_name          = "algblogs-memory-high"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "mem_used_percent"
  namespace           = "CWAgent"
  period              = "60"
  statistic           = "Average"
  threshold           = "85"
  alarm_actions       = [aws_sns_topic.algblogs_alerts.arn]
  dimensions = {
    InstanceId = aws_instance.app.id
  }
}

# Alarm: Low disk space (< 10% free)
resource "aws_cloudwatch_metric_alarm" "disk_full" {
  alarm_name          = "algblogs-disk-full"
  comparison_operator = "LessThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "used_percent"
  namespace           = "CWAgent"
  period              = "60"
  statistic           = "Average"
  threshold           = "10"
  alarm_actions       = [aws_sns_topic.algblogs_alerts.arn]
  dimensions = {
    InstanceId = aws_instance.app.id
    device     = "/dev/xvda1"
    fstype     = "ext4"
    path       = "/"
  }
}

# Alarm: EC2 status checks failing
resource "aws_cloudwatch_metric_alarm" "ec2_status" {
  alarm_name          = "algblogs-ec2-unhealthy"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = "2"
  metric_name         = "StatusCheckFailed"
  namespace           = "AWS/EC2"
  period              = "60"
  statistic           = "Average"
  threshold           = "1"
  alarm_actions       = [aws_sns_topic.algblogs_alerts.arn]
  dimensions = {
    InstanceId = aws_instance.app.id
  }
}

# Alarm: API response time high (> 5 seconds)
resource "aws_cloudwatch_metric_alarm" "api_latency" {
  alarm_name          = "algblogs-api-slow"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "5"
  metric_name         = "TargetResponseTime"
  namespace           = "AWS/ApplicationELB"
  period              = "60"
  statistic           = "Average"
  threshold           = "5"
  alarm_actions       = [aws_sns_topic.algblogs_alerts.arn]
  dimensions = {
    LoadBalancer = aws_lb.main.arn_suffix
  }
}

# Output topic for reference
output "alert_topic_arn" {
  value = aws_sns_topic.algblogs_alerts.arn
}
```

**File**: `infrastructure/terraform_app/variables.tf`

Add:

```hcl
variable "alert_email" {
  description = "Email for CloudWatch alarms"
  type        = string
  default     = "your-email@gmail.com"
}
```

---

## Step 4: CloudWatch Dashboard

**File**: `infrastructure/terraform_app/dashboard.tf` (CREATE NEW)

```hcl
resource "aws_cloudwatch_dashboard" "main" {
  dashboard_name = "algblogs-dashboard"

  dashboard_body = jsonencode({
    widgets = [
      {
        type = "metric"
        properties = {
          metrics = [
            ["AWS/EC2", "CPUUtilization", { stat = "Average" }],
            ["CWAgent", "mem_used_percent", { stat = "Average" }],
            ["CWAgent", "used_percent", { stat = "Average" }],
          ]
          period = 300
          stat   = "Average"
          region = var.aws_region
          title  = "EC2 Resource Utilization"
        }
      },
      {
        type = "log"
        properties = {
          query = "fields @timestamp, @message | filter @message like /ERROR/ | stats count() as error_count"
          region = var.aws_region
          title  = "Error Count (Last 1 Hour)"
        }
      },
      {
        type = "metric"
        properties = {
          metrics = [
            ["AWS/ApplicationELB", "TargetResponseTime"],
            ["AWS/ApplicationELB", "RequestCount"],
            ["AWS/ApplicationELB", "HTTPCode_Target_5XX_Count"],
          ]
          period = 60
          stat   = "Sum"
          region = var.aws_region
          title  = "API Performance"
        }
      },
    ]
  })
}
```

**View dashboard**:

```bash
# AWS Console → CloudWatch → Dashboards → algblogs-dashboard
```

---

## Step 5: API Health Endpoint

**File**: `api/main.py`

Ensure health endpoint exists:

```python
from fastapi import FastAPI
from datetime import datetime

app = FastAPI()

@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.2.3"
    }

@app.get("/ready")
async def readiness_check():
    """Readiness check (can serve requests)"""
    try:
        # Check database connection
        # Check required services
        return {"ready": True}
    except Exception as e:
        return {"ready": False, "error": str(e)}, 503
```

---

## Monitoring Checklist

**Weekly**:

- [ ] Check CloudWatch dashboard
- [ ] Review error logs
- [ ] Check alarm status

**Monthly**:

- [ ] Test alarm triggers (verify email works)
- [ ] Review metrics trends
- [ ] Identify performance improvements

**Daily** (auto):

- ✅ Docker healthchecks restart failed containers
- ✅ CloudWatch Logs agent ships logs to cloud
- ✅ Alarms monitor thresholds continuously

---

## Alert Example

When CPU goes above 80%:

```
Subject: ⚠️ CloudWatch Alarm: algblogs-cpu-high

You are receiving this notification because:
- Alarm: algblogs-cpu-high
- Reason: Threshold Crossed
- Details: Average CPUUtilization (80.5%) > 80%
- Time: 2026-06-01 14:30:00 UTC

Action: SSH to EC2, check docker logs, restart if needed
```

---

## Cost

| Service           | Cost                 |
| ----------------- | -------------------- |
| CloudWatch Logs   | $0.50/month          |
| CloudWatch Alarms | Free (first 10 free) |
| SNS emails        | Free (first 1,000)   |
| **Total**         | **~$0.50/month**     |

---

## Summary

**What you have now**:
✅ Auto-restart failed containers  
✅ Centralized logs in CloudWatch  
✅ Real-time alarms on thresholds  
✅ Email notifications  
✅ Visual dashboard

**You're now operational!**

**Next**: Implementation steps in `06_implementation_checklist.md`
