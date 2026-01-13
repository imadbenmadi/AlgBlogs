# AlgBlogs Databricks Configuration

This directory contains Databricks workspace configuration and initialization scripts.

## Files

-   `workspace_config.yaml`: Main workspace configuration including clusters, libraries, jobs
-   `init_cluster.sh`: Cluster initialization script for installing dependencies and models

## Compute Model

This project is compatible with **serverless-only Databricks workspaces**.

-   Jobs are submitted via `jobs/runs/submit` without specifying compute.
-   Storage access is expected to be via **Unity Catalog external locations / storage credentials**.

## Libraries

### Maven Dependencies

-   Apache Iceberg 1.4.2 (Spark runtime)
-   AWS SDK 2.20.0

### Python Packages

-   great-expectations 0.18.0 (optional; suites exist as reference artifacts)
-   pydantic 2.0.0
-   transformers 4.35.0
-   torch 2.1.0
-   scikit-learn 1.3.0

## Jobs

### daily_batch_pipeline

Scheduled by Airflow (default in this repo: every 10 minutes, configurable)

**Task Flow**:

1. raw_to_staged → Cleaning and standardization
2. enrichment → Emotion classification and topic normalization
3. curated_trends → Trend intelligence (event-based + organic)
4. curated_emotion → Emotion and narrative analytics
5. curated_feed → Feed candidate generation
6. community_health → Community health KPIs

## Setup Instructions

### 1. Configure Databricks CLI

```bash
databricks auth login --host https://dbc-xxxx.cloud.databricks.com
```

Note: Some serverless-only workspaces reject explicit Jobs `compute` / task `compute_key` fields on `jobs/runs/submit`. The JSON submit-run templates in this folder are written to work in those environments by relying on workspace-default serverless compute.

### 2. Unity Catalog + S3 access

Prefer Unity Catalog external locations for S3 access (serverless-friendly). If you do use secrets, treat them as a last resort.

### 3. (Optional) Create Secret Scope

```bash
databricks secrets create-scope --scope algblogs-prod
databricks secrets put --scope algblogs-prod --key aws_access_key
databricks secrets put --scope algblogs-prod --key aws_secret_key
databricks secrets put --scope algblogs-prod --key s3_bucket_name --string-value "algblogs-lakehouse-prod"
databricks secrets put --scope algblogs-prod --key glue_database_name --string-value "algblogs_prod"
```

### 3. Upload Initialization Script

```bash
aws s3 cp init_cluster.sh s3://algblogs-lakehouse-prod/scripts/init_cluster.sh
```

### 4. Create Clusters

Use the Databricks CLI or UI to create clusters based on the configuration in `workspace_config.yaml`.

## Monitoring

-   View job runs in Databricks Workflows UI
-   Check cluster metrics in Cluster UI
-   Monitor costs in Databricks Account Console
