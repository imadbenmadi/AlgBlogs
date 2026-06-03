# Real Domain & HTTPS Deployment

**Goal**: Deploy AlgBlogs on real domain (`algblogs.com`) with HTTPS  
**Cost**: ~$150/year (extremely cheap)  
**Time**: ~30 minutes

---

## Why Real Domain Matters

**Current**: `http://12.34.56.78:8000`  
**Should be**: `https://algblogs.com`

**Problems with IP-only**:

- Users can't remember IPs
- Not SEO-friendly
- No HTTPS = "Not Secure" warning
- Not professional
- Professor will notice!

**With domain**:

- ✅ Professional identity
- ✅ Easy to share (`algblogs.com`)
- ✅ HTTPS support
- ✅ Email reputation (@algblogs.com)
- ✅ Better for demos

---

## Cost Breakdown (What You'll Actually Pay)

### Monthly

| Service         | Cost     | Notes                         |
| --------------- | -------- | ----------------------------- |
| EC2 t3.small    | $9.50    | 730 hours/month, eu-central-1 |
| Elastic IP      | $0       | Free if attached              |
| ECR storage     | $1       | Two images, minimal           |
| S3 backups      | $0.50    | ~5 GB                         |
| Route 53        | $0.50    | Hosted zone                   |
| CloudWatch      | $0.50    | Logs + alarms                 |
| **Total/month** | **~$12** |                               |

### One-Time

| Item          | Cost    |
| ------------- | ------- |
| Domain (.com) | $12     |
| **Total**     | **$12** |

### Annual

- **12 months × $12 = $144/year**
- **+ $12 domain = $156/year total**

**Comparison**:

- Traditional web hosting: $20-50/month = $240-600/year
- **Your solution**: $156/year = **Save ~$100+/year**

✅ **You're actually CHEAPER than traditional hosting**

---

## Step 1: Get a Domain

### Option A: AWS Route 53 (Recommended)

**Pros**:

- Automatic DNS setup
- Integrated with AWS
- Cheap ($12/year for .com)
- Easy HTTPS certificate

**Steps**:

```bash
# Go to AWS Console
# Search for "Route 53"
# Click "Registered domains" → "Register domain"
# Search for "algblogs.com" (or your choice)
# Price shown: ~$12/year
# Complete purchase
# Route 53 auto-creates DNS zone
```

**Done**: Domain points to AWS nameservers automatically

### Option B: Godaddy/Namecheap (Alternative)

**Pros**:

- More domain extensions (.dz, .agency, etc.)
- Personal preference

**Steps**:

```bash
# Buy domain at godaddy.com or namecheap.com
# Get nameservers from Route 53:
#   AWS Console → Route 53 → Hosted zones
#   Copy NS records (ns-123.awsdns-45.com, etc.)
# Update domain nameservers in Godaddy
# Wait 24 hours for DNS propagation
```

**Recommendation**: Route 53 is simpler

---

## Step 2: Update Terraform

**File**: `infrastructure/terraform_app/variables.tf`

Add these variables:

```hcl
variable "domain_name" {
  description = "Domain name for the application"
  type        = string
  default     = "algblogs.com"  # YOUR DOMAIN
}

variable "enable_https" {
  description = "Enable HTTPS"
  type        = bool
  default     = true
}
```

**File**: `infrastructure/terraform_app/route53.tf` (CREATE NEW)

```hcl
# DNS Zone
resource "aws_route53_zone" "main" {
  name = var.domain_name
  tags = {
    Name = "algblogs-zone"
  }
}

# Point domain root to Elastic IP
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

# Optional: API subdomain
resource "aws_route53_record" "api" {
  zone_id = aws_route53_zone.main.zone_id
  name    = "api.${var.domain_name}"
  type    = "A"
  ttl     = 300
  records = [aws_eip.app.public_ip]
}

# Outputs for reference
output "nameservers" {
  value       = aws_route53_zone.main.name_servers
  description = "Route 53 nameservers (for external registrars)"
}

output "zone_id" {
  value       = aws_route53_zone.main.zone_id
  description = "Route 53 hosted zone ID"
}
```

---

## Step 3: Add HTTPS Certificate (Optional but Recommended)

**File**: `infrastructure/terraform_app/acm.tf` (CREATE NEW)

```hcl
# Free SSL certificate from AWS Certificate Manager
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

# Automatic DNS validation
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

  depends_on = [aws_route53_record.cert_validation]
}

output "certificate_arn" {
  value = try(aws_acm_certificate.main[0].arn, "")
}
```

---

## Step 4: Deploy with Domain

```bash
cd infrastructure/terraform_app

# Initialize (first time only)
terraform init

# Plan
terraform plan \
  -var="domain_name=algblogs.com"

# Apply
terraform apply \
  -var="domain_name=algblogs.com"
```

**Wait for**:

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
certificate_arn = "arn:aws:acm:eu-central-1:..."
```

---

## Step 5: Wait for DNS Propagation

DNS takes time to spread worldwide:

```bash
# Check immediately (local)
nslookup algblogs.com

# If returns your Elastic IP: ✅ Working
# If "can't find": ⏳ Wait 5-30 minutes

# Check globally
dig algblogs.com +short
# Should return your Elastic IP

# Alternative: Check in browser
# http://algblogs.com (will fail to connect)
# (Wait a few minutes, try again)
```

**Timeline**:

- Route 53: Instant (< 1 minute)
- External registrars: 5-30 minutes
- Worldwide propagation: 24-48 hours

---

## Step 6: Optional - Add HTTPS/TLS

You have two options:

### Option A: Simple Reverse Proxy with nginx + Let's Encrypt

**Cost**: Free (included in EC2)  
**Setup**: 15 minutes  
**Risk**: Low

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
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

Update EC2 userdata to install nginx + Let's Encrypt:

```bash
#!/bin/bash
# On EC2, request SSL certificate
sudo yum install -y certbot

# Get certificate (one-time)
sudo certbot certonly --standalone \
  -d algblogs.com \
  -d www.algblogs.com \
  --non-interactive \
  --agree-tos \
  --email your-email@gmail.com

# Auto-renew (runs daily)
sudo crontab -e
# Add: 0 0 1 * * /usr/bin/certbot renew --quiet
```

### Option B: AWS Application Load Balancer (ALB)

**Cost**: +$16/month  
**Setup**: 30 minutes  
**Risk**: Higher complexity  
**Benefit**: AWS-managed SSL renewal

Terraform creates ALB, certificates, and redirects HTTP → HTTPS automatically.

**Recommendation**: Use **Option A (nginx)** for simplicity

---

## Step 7: Test Domain & HTTPS

```bash
# Wait 5-10 minutes for DNS

# Test HTTP redirect
curl -I http://algblogs.com
# Should get: 301 (redirect to HTTPS)

# Test HTTPS (if implemented)
curl -I https://algblogs.com
# Should get: 200 OK + valid certificate

# Test in browser
https://algblogs.com
# Should load Users UI
# Green lock = HTTPS working

# Test API
https://algblogs.com:8000/health
# Should return: {"status": "healthy"}
```

---

## Step 8: Update CI/CD

**File**: `.github/workflows/deploy_aws.yml`

```yaml
jobs:
    deploy:
        runs-on: ubuntu-latest
        env:
            DOMAIN: 'algblogs.com' # Add this
        steps:
            # ... existing Terraform steps ...

            - name: Output Deployment URLs
              run: |
                  echo "✅ Deployment Complete!"
                  echo "🌐 Users UI: https://${{ env.DOMAIN }}"
                  echo "🔌 API: https://${{ env.DOMAIN }}:8000"
                  echo "📚 API Docs: https://${{ env.DOMAIN }}:8000/docs"
```

---

## Step 9: Update Frontend API URL

**File**: `users_ui/Dockerfile`

```dockerfile
# Build args
ARG NEXT_PUBLIC_API_URL=https://api.algblogs.com

# Ensure env var is available
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL}

# Rest of Dockerfile...
```

Or update `.github/workflows/deploy_aws.yml`:

```yaml
- name: Build Users UI
  run: |
      docker build users_ui/ \
        --build-arg NEXT_PUBLIC_API_URL=https://api.algblogs.com \
        -t algblogs-users-ui:latest
```

---

## Troubleshooting

### Domain not resolving?

```bash
# Check DNS records
aws route53 list-resource-record-sets \
  --hosted-zone-id Z1234ABCD5678EF

# Check external DNS
nslookup algblogs.com

# Clear local DNS cache
ipconfig /flushdns  # Windows
sudo dscacheutil -flushcache  # Mac
```

### HTTPS certificate issues?

```bash
# Check certificate
openssl s_client -connect algblogs.com:443

# Renew manually
sudo certbot renew --force-renewal

# Check cert expiry
echo | openssl s_client -servername algblogs.com -connect algblogs.com:443 2>/dev/null | openssl x509 -noout -dates
```

### Elastic IP unattached?

```bash
# Make sure EC2 instance exists
terraform apply  # Recreate if needed

# Check EIP attachment
aws ec2 describe-addresses --region eu-central-1
```

---

## Demo Checklist

For your presentation:

- [ ] Domain registered in Route 53
- [ ] DNS resolves (`nslookup algblogs.com`)
- [ ] App loads at `https://algblogs.com`
- [ ] HTTPS certificate valid (green lock)
- [ ] API accessible at `https://algblogs.com:8000/docs`
- [ ] Terraform provisions in one command
- [ ] Code push auto-deploys within 5 minutes

---

## Summary

```
Investment: $156/year
Return: Professional platform + professor impressed

You now have:
✅ Real domain (algblogs.com)
✅ HTTPS/TLS security
✅ Professional appearance
✅ Easy to share & demo
✅ Production-ready infrastructure
```

**Next**: Database backups in `04_backup_recovery.md`
