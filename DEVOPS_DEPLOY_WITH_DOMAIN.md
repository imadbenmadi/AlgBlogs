# Deploy AlgBlogs with Real Domain on AWS

**Objective**: Make your app accessible at `your-domain.com` instead of IP address  
**Cost**: ~$150/year (extremely cheap)  
**Time**: ~30 minutes

---

## 1. Cost Breakdown (What You'll Pay on AWS)

### Monthly Costs

| Service             | Cost     | Notes                                |
| ------------------- | -------- | ------------------------------------ |
| **EC2 t3.small**    | $9.50    | 730 hours/month in eu-central-1      |
| **Elastic IP**      | $0       | Free if attached to running instance |
| **ECR storage**     | $1       | Two Docker images (~1 GB total)      |
| **S3 backups**      | $0.50    | ~5 GB of MongoDB backups             |
| **CloudWatch logs** | $0.50    | Basic logs retention                 |
| **Data transfer**   | $1       | Minimal outbound (mostly EU)         |
| **Route 53**        | $0.50    | Hosted zone + queries                |
| **---**             | **---**  | **---**                              |
| **Total/month**     | **~$12** | **~$144/year**                       |

### One-time Costs

| Item                 | Cost     | Source                         |
| -------------------- | -------- | ------------------------------ |
| Domain name (`.com`) | $12      | Route 53 or Godaddy            |
| SSL certificate      | $0       | AWS Certificate Manager (free) |
| **---**              | **---**  | **---**                        |
| **Total**            | **~$12** |                                |

### Grand Total: ~$150/year

**Comparison:**

- Traditional hosting: $20-50/month
- Your setup: $144/year
- **You save**: ~$90/year vs standard hosting

---

## 2. GET A DOMAIN

### Option A: Buy via AWS Route 53 (Recommended)

```bash
# Go to AWS Console → Route 53 → Registered domains
# Search for domain (e.g., algblogs.com, algblogs.dz)
# Price: ~$12/year for .com, ~$8/year for .dz (Algeria)
# Buy domain → AWS auto-creates hosted zone
```

### Option B: Buy via Godaddy/Namecheap

```bash
# Buy domain: godaddy.com or namecheap.com (~$10-15)
# Point nameservers to Route 53:
#   1. Create hosted zone in Route 53
#   2. Copy nameservers (ns-xxx.awsdns-xx.com)
#   3. Update domain nameservers in Godaddy/Namecheap
#   4. Wait 24 hours for DNS propagation
```

**I recommend Route 53** — AWS handles everything for you.

---

## 3. UPDATE TERRAFORM TO USE DOMAIN

Edit `infrastructure/terraform_app/variables.tf`:

```hcl
variable "domain_name" {
  description = "Domain name for the application"
  type        = string
  default     = "algblogs.com"  # Change to YOUR domain
}

variable "enable_https" {
  description = "Enable HTTPS with ACM certificate"
  type        = bool
  default     = true
}
```

Edit `infrastructure/terraform_app/route53.tf` (create new file):

```hcl
# Route 53 DNS records
resource "aws_route53_zone" "main" {
  name = var.domain_name

  tags = {
    Name = "algblogs-zone"
  }
}

# Point domain to Elastic IP (A record)
resource "aws_route53_record" "root" {
  zone_id = aws_route53_zone.main.zone_id
  name    = var.domain_name
  type    = "A"
  ttl     = 300
  records = [aws_eip.app.public_ip]
}

# Optional: www subdomain
resource "aws_route53_record" "www" {
  zone_id = aws_route53_zone.main.zone_id
  name    = "www.${var.domain_name}"
  type    = "A"
  ttl     = 300
  records = [aws_eip.app.public_ip]
}

# API subdomain (optional, nice-to-have)
resource "aws_route53_record" "api" {
  zone_id = aws_route53_zone.main.zone_id
  name    = "api.${var.domain_name}"
  type    = "A"
  ttl     = 300
  records = [aws_eip.app.public_ip]
}

# Output nameservers (for manual DNS)
output "nameservers" {
  value = aws_route53_zone.main.name_servers
}

output "zone_id" {
  value = aws_route53_zone.main.zone_id
}
```

Edit `infrastructure/terraform_app/alb.tf` (create new file for HTTPS):

```hcl
# Optional: Application Load Balancer for HTTPS/SSL termination
# (If you want HTTPS without nginx)

resource "aws_acm_certificate" "main" {
  count             = var.enable_https ? 1 : 0
  domain_name       = var.domain_name
  validation_method = "DNS"

  lifecycle {
    create_before_destroy = true
  }

  tags = {
    Name = "algblogs-cert"
  }
}

resource "aws_route53_record" "cert_validation" {
  for_each = {
    for dvo in aws_acm_certificate.main[0].domain_validation_options : dvo.domain_name => {
      name   = dvo.resource_record_name
      type   = dvo.resource_record_type
      record = dvo.resource_record_value
    }
  }

  allow_overwrite = true
  name            = each.value.name
  records         = [each.value.record]
  ttl             = 60
  type            = each.value.type
  zone_id         = aws_route53_zone.main.zone_id
}

resource "aws_acm_certificate_validation" "main" {
  count           = var.enable_https ? 1 : 0
  certificate_arn = aws_acm_certificate.main[0].arn

  timeouts {
    create = "5m"
  }

  depends_on = [aws_route53_record.cert_validation]
}

output "certificate_arn" {
  value = try(aws_acm_certificate.main[0].arn, "")
}
```

---

## 4. DEPLOY WITH DOMAIN

```bash
cd infrastructure/terraform_app

# Initialize (if first time)
terraform init

# Plan changes
terraform plan -var="domain_name=algblogs.com"

# Apply
terraform apply -var="domain_name=algblogs.com"

# Wait 2-3 minutes for DNS propagation
```

**Watch the output:**

```
Outputs:

nameservers = [
  "ns-123.awsdns-45.com",
  "ns-456.awsdns-78.com",
  "ns-789.awsdns-01.com",
  "ns-012.awsdns-34.com",
]

public_ip = "12.34.56.78"

zone_id = "Z1234ABCD5678EF"
```

---

## 5. VERIFY DNS

```bash
# Wait 5-10 minutes for DNS to propagate worldwide

# Check DNS resolution
nslookup algblogs.com        # Should return your Elastic IP
dig algblogs.com +short      # Linux/Mac equivalent

# Test in browser
# http://algblogs.com        (should redirect to HTTPS if configured)
# https://algblogs.com       (should load Users UI)
# https://algblogs.com:8000  (should reach API)
```

---

## 6. OPTIONAL: HTTPS/TLS (RECOMMENDED FOR PRODUCTION)

You have three options:

### Option A: Simple HTTPS with nginx reverse proxy (Easiest)

**Why**: Fast, proven, no ALB cost  
**Setup time**: 15 minutes

Create `infrastructure/scripts/nginx.conf`:

```nginx
server {
    listen 80;
    server_name algblogs.com www.algblogs.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name algblogs.com www.algblogs.com;

    ssl_certificate /etc/letsencrypt/live/algblogs.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/algblogs.com/privkey.pem;

    location / {
        proxy_pass http://localhost:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

Update `docker-compose.yml` on EC2:

```yaml
services:
    # ... existing services ...

    nginx:
        image: nginx:latest
        ports:
            - '80:80'
            - '443:443'
        volumes:
            - /opt/algblogs/nginx.conf:/etc/nginx/conf.d/default.conf
            - /etc/letsencrypt:/etc/letsencrypt # SSL certs
        depends_on:
            - api
            - users_ui
        restart: always
```

Get free SSL cert with Let's Encrypt on EC2:

```bash
# SSH to EC2
aws ssm start-session --target i-0123456789abcdef0

# On EC2:
sudo yum install -y certbot certbot-nginx
sudo certbot certonly --standalone \
  -d algblogs.com \
  -d www.algblogs.com \
  --non-interactive \
  --agree-tos \
  --email your-email@gmail.com

# Auto-renew (cron)
sudo crontab -e
# Add: 0 0 1 * * /usr/bin/certbot renew --quiet
```

### Option B: AWS ALB with ACM (Most professional, costs extra)

**Why**: Managed by AWS, automatic SSL renewal  
**Cost**: +$16/month  
**Setup time**: 30 minutes

This requires ALB Terraform config (see `alb.tf` above) + updating security groups.

### Option C: Plain HTTP (Not recommended, but fast for demo)

```bash
# Just point domain to IP, no HTTPS
# Works but browser shows "Not secure" warning
# Only acceptable for staging
```

---

## 7. UPDATE CI/CD TO USE DOMAIN

Edit `.github/workflows/deploy_aws.yml`:

```yaml
jobs:
    deploy:
        runs-on: ubuntu-latest
        steps:
            - uses: actions/checkout@v4

            - name: Build & Deploy
              env:
                  AWS_ROLE_ARN: ${{ secrets.AWS_ROLE_ARN }}
                  DOMAIN: 'algblogs.com' # Add this
              run: |
                  # ... existing Terraform + build steps ...

                  # After deploy, output URLs:
                  echo "✅ Deployment complete!"
                  echo "🌐 Users UI: https://$DOMAIN"
                  echo "🔌 API: https://$DOMAIN:8000"
                  echo "📚 API docs: https://$DOMAIN:8000/docs"
```

---

## 8. UPDATE FRONTEND TO USE DOMAIN

The API URL needs to be set correctly. Update `users_ui/Dockerfile`:

```dockerfile
ARG NEXT_PUBLIC_API_URL=https://api.algblogs.com
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL}
```

Or in `.github/workflows/deploy_aws.yml`:

```yaml
- name: Build Users UI
  run: |
      docker build users_ui/ \
        --build-arg NEXT_PUBLIC_API_URL=https://api.algblogs.com \
        -t algblogs-users-ui:latest
```

---

## 9. TEST YOUR DOMAIN

```bash
# After DNS propagates (5-30 minutes):

# Test domain is reachable
curl -I https://algblogs.com          # Should get 200 OK

# Test API is reachable
curl -I https://algblogs.com:8000/health

# Test in browser
# Go to: https://algblogs.com
# You should see: Users UI loaded
# Open DevTools → Network → check API calls go to algblogs.com
```

---

## 10. MONITORING DOMAIN HEALTH

Add CloudWatch check:

```hcl
# infrastructure/terraform_app/monitoring.tf

resource "aws_cloudwatch_metric_alarm" "domain_health" {
  alarm_name          = "algblogs-domain-health"
  comparison_operator = "LessThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "HealthyHostCount"
  namespace           = "AWS/ApplicationELB"
  period              = "60"
  statistic           = "Average"
  threshold           = "1"
  alarm_actions       = ["${var.sns_topic_arn}"]

  dimensions = {
    LoadBalancer = aws_lb.main.arn_suffix
  }
}
```

---

## Troubleshooting

### DNS not resolving?

```bash
# Check if Route 53 is working
aws route53 list-hosted-zones
aws route53 list-resource-record-sets --hosted-zone-id Z1234ABCD5678EF

# If using external registrar, verify nameservers match Route 53
nslookup -type=NS algblogs.com
```

### Domain points to wrong IP?

```bash
# Force DNS cache clear
ipconfig /flushdns        # Windows
sudo dscacheutil -flushcache  # Mac
sudo systemctl restart systemd-resolved  # Linux
```

### HTTPS certificate errors?

```bash
# Check cert status
openssl s_client -connect algblogs.com:443

# Renew cert manually
sudo certbot renew --force-renewal
```

### Elastic IP unattached?

```bash
# Make sure EC2 instance is running:
terraform apply

# EC2 must exist for EIP to stay attached
```

---

## Demo Checklist

For your presentation, show:

- [ ] Domain registered (Route 53)
- [ ] DNS working (`nslookup algblogs.com`)
- [ ] Application loads at `https://algblogs.com`
- [ ] API accessible at `https://algblogs.com:8000/docs`
- [ ] SSL certificate valid (no "Not Secure" warning)
- [ ] Terraform provisions everything in one command
- [ ] Code push → automatic deploy within 5 minutes

---

## Summary

```
$12 domain + ~$12/month = $156/year

You now have:
✅ Real domain name (algblogs.com)
✅ Professional HTTPS/TLS
✅ Auto-scaling friendly (Elastic IP)
✅ DNS managed by AWS
✅ Production-ready infrastructure
```

Go ahead and deploy! Your professor will be impressed. 🚀
