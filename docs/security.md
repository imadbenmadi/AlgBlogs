# AlgBlogs Intelligence Platform - Security Documentation

## Security Overview

This document outlines the security architecture, controls, and best practices for the AlgBlogs Intelligence Platform.

## Security Principles

1. **Defense in Depth**: Multiple layers of security controls
2. **Least Privilege**: Minimal access rights for users and services
3. **Zero Trust**: Verify explicitly, assume breach
4. **Data Protection**: Encryption at rest and in transit
5. **Auditability**: Comprehensive logging and monitoring

## Architecture Security

### Network Security

```
┌─────────────────────────────────────────────────────────┐
│                    Public Internet                      │
└────────────────────────┬────────────────────────────────┘
                         │
                    ┌────▼────┐
                    │  WAF    │ (AWS WAF)
                    └────┬────┘
                         │
                    ┌────▼────┐
                    │   ALB   │ (Load Balancer)
                    └────┬────┘
                         │
          ┌──────────────┼──────────────┐
          │              │              │
    ┌─────▼─────┐  ┌────▼────┐  ┌─────▼─────┐
    │ API (VPC) │  │Airflow  │  │ Databricks│
    │           │  │ (VPC)   │  │  (VPC)    │
    └─────┬─────┘  └────┬────┘  └─────┬─────┘
          │             │              │
          └─────────────┼──────────────┘
                        │
                   ┌────▼────┐
                   │   S3    │ (VPC Endpoint)
                   └─────────┘
```

**Controls:**

-   VPC isolation for all compute resources
-   Security groups with minimal ingress rules
-   VPC endpoints for S3 access (no internet gateway)
-   AWS WAF for API protection
-   TLS 1.2+ for all communications

### Access Control

#### Unity Catalog (Serverless) Data Access

When running on **Databricks Serverless**, access to S3 paths is controlled by **Unity Catalog**:

-   Any direct access to `s3://...` paths must be covered by a UC **External Location** (backed by a **Storage Credential**).
-   IAM permissions alone are not sufficient if UC does not have an external location that is a parent of the path.
-   Typical failure mode is:
    -   `[NO_PARENT_EXTERNAL_LOCATION_FOR_PATH] No parent external location was found for path 's3://...'.`

Operationally, this means the lakehouse bucket (e.g. `s3://algblogs-lakehouse-prod/`) must be registered as an external location, and the job principal must be granted:

-   `READ FILES`, `WRITE FILES`
-   `CREATE EXTERNAL TABLE`

See [infrastructure/databricks/uc_external_location_setup.sql](../infrastructure/databricks/uc_external_location_setup.sql) for the setup template.

#### IAM Roles & Policies

**Databricks Role:**

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"],
            "Resource": "arn:aws:s3:::algblogs-lakehouse-prod/*",
            "Condition": {
                "StringLike": {
                    "s3:prefix": ["raw/*", "staged/*", "curated/*"]
                }
            }
        },
        {
            "Effect": "Allow",
            "Action": [
                "glue:GetDatabase",
                "glue:GetTable",
                "glue:GetPartitions"
            ],
            "Resource": "*"
        }
    ]
}
```

**Airflow Role:**

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": ["s3:GetObject", "s3:ListBucket"],
            "Resource": [
                "arn:aws:s3:::algblogs-lakehouse-prod",
                "arn:aws:s3:::algblogs-lakehouse-prod/*"
            ]
        }
    ]
}
```

**API Role:**

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": ["s3:GetObject"],
            "Resource": "arn:aws:s3:::algblogs-lakehouse-prod/curated/*"
        }
    ]
}
```

#### Service Accounts

| Service         | Account         | Permissions              | Rotation |
| --------------- | --------------- | ------------------------ | -------- |
| Databricks      | databricks-prod | S3 read/write, Glue read | 90 days  |
| Airflow         | airflow-prod    | S3 read, trigger jobs    | 90 days  |
| API             | api-prod        | S3 read (curated only)   | 90 days  |
| Admin Dashboard | admin-prod      | Full (with MFA)          | 30 days  |

### Data Encryption

#### Encryption at Rest

**S3 Buckets:**

-   Algorithm: AES-256
-   Key Management: AWS KMS
-   Bucket policies enforce encryption

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Deny",
            "Principal": "*",
            "Action": "s3:PutObject",
            "Resource": "arn:aws:s3:::algblogs-lakehouse-prod/*",
            "Condition": {
                "StringNotEquals": {
                    "s3:x-amz-server-side-encryption": "AES256"
                }
            }
        }
    ]
}
```

**Iceberg Tables:**

-   Parquet files encrypted via S3 encryption
-   Metadata encrypted
-   Manifest files encrypted

**Databases:**

-   Glue Catalog: Encryption enabled
-   Databricks: DBFS encryption enabled

#### Encryption in Transit

-   TLS 1.2+ for all API communications
-   HTTPS only (HTTP redirects to HTTPS)
-   Certificate management via ACM
-   Perfect Forward Secrecy enabled

### Authentication & Authorization

#### API Authentication

**Current:**

-   API keys for admin operations
-   Rate limiting per key

**Planned (Phase 2):**

```python
# JWT token authentication
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    # Verify JWT signature and expiration
    # Return user identity
    return user_identity
```

#### User Authorization

**Role-Based Access Control (RBAC):**

| Role        | Permissions                                              |
| ----------- | -------------------------------------------------------- |
| User        | Read feed, view trends                                   |
| Moderator   | Review moderation queue, flag content                    |
| Admin       | Manage manual events, trigger pipelines, view DQ reports |
| Super Admin | Full access, user management                             |

**Implementation:**

```python
def require_role(required_role: str):
    def decorator(func):
        async def wrapper(*args, user=Depends(verify_token), **kwargs):
            if user.role not in [required_role, "super_admin"]:
                raise HTTPException(status_code=403, detail="Insufficient permissions")
            return await func(*args, user=user, **kwargs)
        return wrapper
    return decorator

@app.post("/admin/events")
@require_role("admin")
async def create_manual_event(event: ManualEventRequest, user: User):
    # Create event
    pass
```

## Data Security

### Sensitive Data Handling

**PII Classification:**

| Data Type    | Sensitivity | Storage       | Retention |
| ------------ | ----------- | ------------- | --------- |
| User ID      | Medium      | Pseudonymized | 2 years   |
| Wilaya ID    | Low         | Clear text    | Permanent |
| Post content | Medium      | Clear text    | 2 years   |
| Email        | High        | Not stored    | N/A       |
| IP address   | Medium      | Hashed        | 90 days   |

**Data Masking:**

```python
# Mask user_id in logs
def mask_user_id(user_id: str) -> str:
    return hashlib.sha256(user_id.encode()).hexdigest()[:8]

logger.info(f"Processing feed for user: {mask_user_id(user_id)}")
```

### Data Access Auditing

**Audit Log Structure:**

```python
{
  "timestamp": "2024-01-15T10:30:00Z",
  "user_id": "admin123",
  "action": "read",
  "resource": "algblogs_catalog.curated.feed_candidates_daily",
  "query": "SELECT * FROM ... WHERE date = '2024-01-15'",
  "ip_address": "10.0.1.50",
  "status": "success",
  "rows_accessed": 1500
}
```

**Audit Queries:**

```sql
-- Who accessed sensitive data?
SELECT user_id, COUNT(*) as access_count
FROM audit_logs
WHERE resource LIKE '%posts_clean%'
  AND timestamp >= '2024-01-01'
GROUP BY user_id
ORDER BY access_count DESC;

-- Unusual access patterns
SELECT user_id, action, COUNT(*) as count
FROM audit_logs
WHERE timestamp >= NOW() - INTERVAL 1 DAY
  AND action = 'delete'
GROUP BY user_id, action
HAVING count > 10;
```

## Content Security

### Content Moderation

**Toxicity Detection:**

```python
from transformers import pipeline

toxicity_classifier = pipeline(
    "text-classification",
    model="unitary/toxic-bert"
)

def check_toxicity(content: str) -> dict:
    result = toxicity_classifier(content)[0]
    return {
        "toxicity_score": result['score'],
        "decision": "flagged" if result['score'] > 0.7 else "approved"
    }
```

**Thresholds:**

-   Toxicity > 0.7: Automatically flagged
-   Hate speech > 0.8: Automatically blocked
-   Violence > 0.8: Automatically blocked

**Review Process:**

1. Automated detection flags content
2. Moderator reviews flagged content
3. Manual decision: approve/block/escalate
4. User notification (if blocked)
5. Appeal process

### Content Validation

**Input Sanitization:**

```python
from bleach import clean

def sanitize_content(content: str) -> str:
    # Remove HTML tags
    content = clean(content, tags=[], strip=True)

    # Remove SQL injection attempts
    content = content.replace("'", "''")

    # Limit length
    content = content[:10000]

    return content
```

**Rate Limiting:**

```python
from fastapi_limiter import FastAPILimiter
from fastapi_limiter.depends import RateLimiter

@app.post("/admin/events")
@limiter.limit("10/minute")
async def create_manual_event(request: Request, event: ManualEventRequest):
    # Create event
    pass
```

## Infrastructure Security

### Secrets Management

**AWS Secrets Manager:**

```python
import boto3
import json

def get_secret(secret_name: str) -> dict:
    client = boto3.client('secretsmanager', region_name='eu-central-1')

    try:
        response = client.get_secret_value(SecretId=secret_name)
        return json.loads(response['SecretString'])
    except Exception as e:
        logger.error(f"Error retrieving secret: {e}")
        raise

# Usage
db_credentials = get_secret("algblogs/prod/db-credentials")
api_key = get_secret("algblogs/prod/api-key")
```

**Databricks Secrets:**

```python
# In Databricks notebook
aws_access_key = dbutils.secrets.get(scope="algblogs-prod", key="aws_access_key")
aws_secret_key = dbutils.secrets.get(scope="algblogs-prod", key="aws_secret_key")
```

**Environment Variables:**

```bash
# Never commit to git
export AWS_ACCESS_KEY_ID=<secret>
export AWS_SECRET_ACCESS_KEY=<secret>
export API_SECRET_KEY=<secret>

# Use .env files (gitignored)
# Load with python-dotenv
```

### Container Security

**Docker Best Practices:**

```dockerfile
# Use minimal base image
FROM python:3.11-slim

# Run as non-root user
RUN useradd -m -u 1000 appuser
USER appuser

# Copy only necessary files
COPY --chown=appuser:appuser requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Scan for vulnerabilities
# docker scan algblogs-api:latest
```

**Kubernetes Security:**

```yaml
apiVersion: v1
kind: Pod
metadata:
    name: algblogs-api
spec:
    securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        fsGroup: 1000
    containers:
        - name: api
          image: algblogs-api:latest
          securityContext:
              allowPrivilegeEscalation: false
              readOnlyRootFilesystem: true
              capabilities:
                  drop: ["ALL"]
```

## Compliance

### GDPR Compliance

**Data Subject Rights:**

1. **Right to Access:**

    ```sql
    -- Export all user data
    SELECT * FROM algblogs_catalog.staged.posts_clean
    WHERE user_id = 'user123';
    ```

2. **Right to Erasure:**

    ```sql
    -- Delete user data
    DELETE FROM algblogs_catalog.raw.posts WHERE user_id = 'user123';
    DELETE FROM algblogs_catalog.staged.posts_clean WHERE user_id = 'user123';
    -- Continue for all tables...
    ```

3. **Right to Portability:**

    ```python
    # Export user data to JSON
    def export_user_data(user_id: str) -> dict:
        return {
            "posts": get_user_posts(user_id),
            "comments": get_user_comments(user_id),
            "engagement": get_user_engagement(user_id)
        }
    ```

4. **Right to Object:**
    - Opt-out of emotion analysis
    - Opt-out of trend tracking
    - Opt-out of feed personalization

**Data Processing Records:**

-   Purpose of processing documented
-   Legal basis documented
-   Retention periods defined
-   Third-party processors listed

### Compliance Monitoring

**Automated Checks:**

```python
# Check for unencrypted data
def check_s3_encryption():
    s3 = boto3.client('s3')
    response = s3.get_bucket_encryption(Bucket='algblogs-lakehouse-prod')
    assert response['ServerSideEncryptionConfiguration']

# Check for public access
def check_s3_public_access():
    s3 = boto3.client('s3')
    response = s3.get_public_access_block(Bucket='algblogs-lakehouse-prod')
    assert response['PublicAccessBlockConfiguration']['BlockPublicAcls']

# Run daily
schedule.every().day.at("08:00").do(check_s3_encryption)
schedule.every().day.at("08:00").do(check_s3_public_access)
```

## Incident Response

### Security Incident Workflow

1. **Detection**

    - Automated alerts (CloudWatch, GuardDuty)
    - User reports
    - Audit log anomalies

2. **Assessment**

    - Severity classification (P0-P4)
    - Impact analysis
    - Containment strategy

3. **Containment**

    - Isolate affected systems
    - Revoke compromised credentials
    - Block malicious IPs

4. **Eradication**

    - Remove malware/backdoors
    - Patch vulnerabilities
    - Update security rules

5. **Recovery**

    - Restore from backups
    - Verify system integrity
    - Resume operations

6. **Post-Incident**
    - Root cause analysis
    - Document lessons learned
    - Update runbooks

### Contact Information

**Security Team:**

-   Email: security@algblogs.com
-   Slack: #security-incidents
-   On-call: security-oncall@algblogs.com

**Escalation:**

-   P0 (Critical): Immediate notification, all hands
-   P1 (High): Notify within 15 minutes
-   P2 (Medium): Notify within 1 hour
-   P3 (Low): Notify within 1 day

## Security Checklist

### Monthly Security Review

-   [ ] Review IAM permissions
-   [ ] Rotate service account credentials
-   [ ] Review audit logs for anomalies
-   [ ] Check for unused resources
-   [ ] Update security group rules
-   [ ] Review API key usage
-   [ ] Check S3 bucket policies
-   [ ] Scan container images
-   [ ] Review access logs
-   [ ] Test backup restoration

### Quarterly Security Audit

-   [ ] Penetration testing
-   [ ] Vulnerability scanning
-   [ ] Compliance review
-   [ ] Disaster recovery drill
-   [ ] Security training
-   [ ] Policy updates
-   [ ] Third-party assessments

## Best Practices

1. **Never commit secrets** to version control
2. **Use MFA** for all admin accounts
3. **Rotate credentials** regularly
4. **Apply least privilege** to all roles
5. **Enable audit logging** for all resources
6. **Encrypt everything** at rest and in transit
7. **Validate all inputs** from users
8. **Monitor continuously** for anomalies
9. **Patch promptly** when vulnerabilities discovered
10. **Test disaster recovery** procedures regularly
