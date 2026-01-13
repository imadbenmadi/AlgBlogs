# AlgBlogs Intelligence Platform - Architecture Documentation

## Overview

The AlgBlogs Intelligence Platform is a cloud-native data engineering system that powers user-facing feeds, administrative operations, and analytics reporting. The platform implements the end-to-end data lifecycle: **Ingestion → Processing → Data Quality → Lineage/Metadata → Delivery as Data Product**.

## Architecture Principles

### 1. Medallion Architecture (Bronze/Silver/Gold)

-   **RAW (Bronze)**: Immutable, append-only source data
-   **STAGED (Silver)**: Cleaned, standardized, validated data
-   **CURATED (Gold)**: Business-ready data products

### 2. Table Format

-   Apache Iceberg for ACID transactions and time travel
-   AWS Glue Catalog for metadata management
-   Partitioning for query performance

### 3. Compute Strategy

-   Databricks for Spark batch processing (serverless-friendly)
-   Airflow for orchestration
-   Compute is intentionally submitted without an explicit cluster spec for compatibility with serverless-only workspaces

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Data Sources                                │
├─────────────────┬───────────────┬──────────────┬────────────────┤
│  App Database   │  Event Stream │  Admin Panel │  External APIs │
└────────┬────────┴───────┬───────┴──────┬───────┴────────┬────────┘
         │                │              │                │
         └────────────────┴──────────────┴────────────────┘
                                │
                    ┌───────────▼───────────┐
                    │   INGESTION LAYER     │
                    │  (S3 Raw Landing)     │
                    └───────────┬───────────┘
                                │
                    ┌───────────▼───────────┐
                    │  RAW LAYER (Bronze)   │
                    │  - posts_raw          │
                    │  - comments_raw       │
                    │  - engagement_raw     │
                    │  - manual_events_raw  │
                    └───────────┬───────────┘
                                │
                    ┌───────────▼───────────┐
                    │  PROCESSING LAYER     │
                    │  (Databricks Spark)   │
                    │  - Cleaning           │
                    │  - Deduplication      │
                    │  - Enrichment         │
                    └───────────┬───────────┘
                                │
                    ┌───────────▼───────────┐
                    │ STAGED LAYER (Silver) │
                    │  - posts_clean        │
                    │  - comments_clean     │
                    │  - engagement_clean   │
                    │  - manual_events_clean│
                    └───────────┬───────────┘
                                │
                    ┌───────────▼───────────┐
                    │  ENRICHMENT LAYER     │
                    │  - Emotion Analysis   │
                    │  - Topic Normalization│
                    └───────────┬───────────┘
                                │
                    ┌───────────▼───────────┐
                    │ CURATED LAYER (Gold)  │
                    │  - topic_trends_daily │
                    │  - topic_emotion_daily│
                    │  - feed_candidates    │
                    │  - moderation_flags   │
                    │  - community_health   │
                    └───────────┬───────────┘
                                │
         ┌──────────────────────┼──────────────────────┐
         │                      │                      │
┌────────▼────────┐  ┌─────────▼─────────┐  ┌────────▼────────┐
│  User Feed API  │  │  Admin Dashboard  │  │  Analytics API  │
└─────────────────┘  └───────────────────┘  └─────────────────┘
```

## Component Architecture

### 1. Storage Layer (S3)

```
s3://algblogs-lakehouse-prod/
├── raw/                    # Immutable source data
│   ├── posts/
│   ├── comments/
│   ├── engagement_events/
│   └── manual_events/
├── staged/                 # Cleaned data
│   ├── posts_clean/
│   ├── comments_clean/
│   ├── engagement_clean/
│   └── manual_events_clean/
├── curated/               # Data products
│   ├── trends/
│   ├── emotion/
│   ├── feed/
│   ├── moderation/
│   └── community_health/
├── metadata/              # Pipeline metadata
│   └── pipeline_runs/
└── dq-reports/           # Data quality reports
```

### 2. Processing Layer (Databricks)

**Compute Model:**

-   Compatible with serverless-only Databricks workspaces (Jobs submit payload omits explicit compute)
-   If your workspace uses job clusters, you can add compute configuration in Databricks Workflows/Jobs

**Libraries:**

-   Apache Iceberg (Spark runtime)
-   Transformers / PyTorch (ML enrichment)
-   Great Expectations suites exist as reference artifacts (not the current runtime DQ engine)

### 3. Orchestration Layer (Airflow)

**DAGs:**

-   `algblogs_daily_batch_pipeline`: Scheduled every 10 minutes by default (`*/10 * * * *`, configurable)
-   `algblogs_backfill_pipeline`: Manual backfill up to 90 days

**Task Dependencies:**

```
raw_to_staged → enrichment → [curated_products] → curated_feed → dq_validation → metadata
```

### 4. API Layer (FastAPI)

**Endpoints:**

-   `/feed`: User-facing personalized feed
-   `/trends`: Trending topics
-   `/admin/pipelines/runs`: Pipeline monitoring
-   `/admin/pipelines/run`: Trigger pipeline
-   `/admin/events`: Manual event management
-   `/admin/moderation/queue`: Moderation queue

### 5. Data Catalog (AWS Glue)

**Databases:**

-   `algblogs_prod.raw`: Raw tables
-   `algblogs_prod.staged`: Staged tables
-   `algblogs_prod.curated`: Curated tables
-   `algblogs_prod.enriched`: Enriched tables
-   `algblogs_prod.metadata`: Metadata tables

## Data Flow

### Daily Batch Pipeline

1. **Ingestion** (batch / on-demand)

    - API can write append-only JSONL events to S3 raw (or local fallback in `local_seed/`)
    - Admin creates manual events via API
    - Streaming sources (e.g., Kafka) are optional and not required for the current batch pipeline

2. **Raw to Staged**

    - Read raw data from S3
    - Apply schema enforcement
    - Deduplicate records
    - Normalize timestamps and IDs
    - Add wilaya names
    - Write to staged Iceberg tables

3. **Enrichment**

    - Load emotion classification model
    - Apply to posts and comments
    - Normalize topics from tags
    - Write to enriched tables

4. **Curated Products** (parallel)

    - **Trends**: Calculate event-based and organic trends
    - **Emotion**: Aggregate emotion distributions
    - **Moderation**: Apply toxicity detection
    - **Community Health**: Compute KPIs

5. **Feed Generation**

    - Calculate multi-factor scores
    - Rank by segment
    - Write top 100 per segment

6. **Data Quality**

    - Run Spark-based validation checks
    - Generate DQ report artifacts
    - Fail the run on violations

7. **Metadata**
    - Record pipeline run metrics
    - Update lineage tracking

## Technology Stack

### Infrastructure

-   **Cloud Provider**: AWS
-   **Storage**: S3
-   **Catalog**: AWS Glue
-   **Compute**: Databricks
-   **Orchestration**: Apache Airflow
-   **IaC**: Terraform

### Data Engineering

-   **Processing**: Apache Spark (PySpark)
-   **Table Format**: Apache Iceberg
-   **Quality**: Spark-based validator (GE suites are reference artifacts)
-   **ML/AI**: Transformers, PyTorch

### Application

-   **API**: FastAPI
-   **Dashboard**: Next.js (Admin Dashboard + User Website)
-   **Authentication**: JWT (implemented for admin/user flows)

## Scalability

### Data Volume

-   **Current**: ~10K posts/day, ~50K events/day
-   **Target**: 100K posts/day, 500K events/day
-   **Partitioning**: By date and wilaya_id
-   **Compaction**: Weekly optimization

### Query Performance

-   **Feed API**: < 100ms (indexed by segment_id)
-   **Trends API**: < 200ms (pre-aggregated)
-   **Admin API**: < 500ms (metadata tables)

### Cost Optimization

-   Prefer serverless / managed compute where available
-   Lifecycle policies (IA after 90 days, Glacier after 365 days)
-   Query result caching
-   Partition pruning

## Security

### Data Protection

-   S3 encryption at rest (AES-256)
-   VPC endpoints for S3 access
-   IAM role-based access control
-   No public bucket access

### API Security

-   JWT authentication (admin/user flows)
-   Rate limiting
-   CORS configuration

### Compliance

-   Data retention policies
-   User privacy controls
-   Audit logging
-   GDPR considerations

## Monitoring & Observability

### Metrics

-   Pipeline execution times
-   Data quality scores
-   API latency
-   Resource utilization

### Alerts

-   Pipeline failures
-   DQ check failures
-   High toxicity content
-   API errors

### Dashboards

-   Databricks job monitoring
-   Airflow UI
-   CloudWatch metrics
-   Custom admin dashboard

## Disaster Recovery

### Backup Strategy

-   S3 versioning enabled
-   Cross-region replication (optional)
-   Iceberg time travel (7 days)
-   Pipeline metadata retention

### Recovery Procedures

1. Identify failed partition
2. Run backfill pipeline for date range
3. Validate data quality
4. Re-run downstream dependencies

## Future Enhancements

1. **Real-time Processing**

    - Optional Kafka streaming for real-time feeds
    - Structured Streaming for low-latency augmentation (batch remains source of truth)

2. **Advanced ML**

    - Topic modeling
    - User clustering
    - Recommendation engine

3. **Multi-region**

    - Global deployment
    - Regional data lakes
    - CDN for API

4. **Data Mesh**
    - Domain-oriented data products
    - Self-service data platform
    - Federated governance
