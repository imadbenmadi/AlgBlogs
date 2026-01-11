# AlgBlogs Infrastructure - Terraform

This directory contains Terraform configurations for provisioning AWS infrastructure for the AlgBlogs Intelligence Platform.
Short, clear, no fluff.

### Why Terraform is used

-   **Create cloud resources automatically**
-   **Make infrastructure reproducible**
-   **Avoid clicking in AWS console like a monkey**

Example things Terraform creates:

-   AWS S3 buckets
-   EC2 instances
-   IAM roles
-   Databricks workspaces
-   Networking (VPC, subnets)

All defined as **code**.

### One-sentence summary

> Terraform is used to **build the cloud itself using code**, not to process data and not using Python.

---

---

---

---

## Resources Managed

-   **S3 Bucket**: Medallion architecture lakehouse storage
-   **Glue Catalog**: Metadata catalog for Iceberg tables
-   **IAM Roles**: Service roles for Databricks and Airflow
-   **Lifecycle Policies**: Cost optimization for data storage

## S3 Medallion Architecture

```
s3://algblogs-lakehouse-prod/
├── raw/                          # Immutable, append-only raw data
│   ├── posts/
│   ├── comments/
│   ├── engagement_events/
│   └── manual_events/
├── staged/                       # Cleaned, standardized data
│   ├── posts_clean/
│   ├── comments_clean/
│   ├── engagement_clean/
│   └── manual_events_clean/
└── curated/                      # Data products
    ├── trends/
    ├── emotion/
    ├── feed/
    ├── moderation/
    └── community_health/
```

## Usage

### Initialize Terraform

```bash
terraform init
```

### Plan Changes

```bash
terraform plan -var="environment=prod"
```

### Apply Changes

```bash
terraform apply -var="environment=prod"
```

### Destroy Infrastructure (use with caution)

```bash
terraform destroy -var="environment=prod"
```

## Variables

-   `aws_region`: AWS region (default: eu-central-1)
-   `environment`: Environment name (prod, staging, dev)
-   `project_name`: Project prefix (default: algblogs)

## Outputs

-   `lakehouse_bucket_name`: Name of the S3 lakehouse bucket
-   `glue_database_name`: Name of the Glue catalog database
-   `databricks_role_arn`: ARN of the Databricks IAM role
-   `airflow_role_arn`: ARN of the Airflow IAM role

## Security

-   All S3 buckets have encryption enabled
-   Public access is blocked by default
-   IAM roles follow principle of least privilege
-   Bucket versioning enabled for data protection
