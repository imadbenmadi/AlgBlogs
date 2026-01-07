# AlgBlogs Intelligence Platform - Architecture Documentation

## Overview

The AlgBlogs Intelligence Platform is a cloud-native data engineering system that powers user-facing feeds, administrative operations, and analytics reporting. The platform implements the end-to-end data lifecycle: **Ingestion → Processing → Data Quality → Lineage/Metadata → Delivery as Data Product**.

## Architecture Principles

### 1. Medallion Architecture (Bronze/Silver/Gold)
- **RAW (Bronze)**: Immutable, append-only source data
- **STAGED (Silver)**: Cleaned, standardized, validated data
- **CURATED (Gold)**: Business-ready data products

### 2. Table Format
- Apache Iceberg for ACID transactions and time travel
- AWS Glue Catalog for metadata management
- Partitioning for query performance

### 3. Compute Strategy
- Databricks for Spark batch processing
- Airflow for orchestration
- Auto-scaling clusters for cost optimization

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

**Cluster Configuration:**
- **Batch Processing**: i3.xlarge nodes, autoscaling 2-8 workers
- **Streaming**: i3.xlarge nodes, fixed 3 workers
- **Spot instances** with fallback for cost optimization

**Libraries:**
- Apache Iceberg 1.4.2
- Great Expectations 0.18.0
- Transformers 4.35.0 (for ML)
- PyTorch 2.1.0

### 3. Orchestration Layer (Airflow)

**DAGs:**
- `algblogs_daily_batch_pipeline`: Runs daily at 2 AM
- `algblogs_backfill_pipeline`: Manual backfill up to 90 days

**Task Dependencies:**
```
raw_to_staged → enrichment → [curated_products] → curated_feed → dq_validation → metadata
```

### 4. API Layer (FastAPI)

**Endpoints:**
- `/feed`: User-facing personalized feed
- `/trends`: Trending topics
- `/admin/pipelines/runs`: Pipeline monitoring
- `/admin/pipelines/run`: Trigger pipeline
- `/admin/events`: Manual event management
- `/admin/moderation/queue`: Moderation queue

### 5. Data Catalog (AWS Glue)

**Databases:**
- `algblogs_prod.raw`: Raw tables
- `algblogs_prod.staged`: Staged tables
- `algblogs_prod.curated`: Curated tables
- `algblogs_prod.enriched`: Enriched tables
- `algblogs_prod.metadata`: Metadata tables

## Data Flow

### Daily Batch Pipeline

1. **Ingestion** (hourly)
   - Application exports data to S3 raw layer
   - Event streams land in S3 raw layer
   - Admin creates manual events via API

2. **Raw to Staged** (2:00 AM)
   - Read raw data from S3
   - Apply schema enforcement
   - Deduplicate records
   - Normalize timestamps and IDs
   - Add wilaya names
   - Write to staged Iceberg tables

3. **Enrichment** (2:30 AM)
   - Load emotion classification model
   - Apply to posts and comments
   - Normalize topics from tags
   - Write to enriched tables

4. **Curated Products** (3:00 AM, parallel)
   - **Trends**: Calculate event-based and organic trends
   - **Emotion**: Aggregate emotion distributions
   - **Moderation**: Apply toxicity detection
   - **Community Health**: Compute KPIs

5. **Feed Generation** (3:30 AM)
   - Calculate multi-factor scores
   - Rank by segment
   - Write top 100 per segment

6. **Data Quality** (4:00 AM)
   - Run Great Expectations checks
   - Generate DQ reports
   - Alert on failures

7. **Metadata** (4:15 AM)
   - Record pipeline run metrics
   - Update lineage tracking

## Technology Stack

### Infrastructure
- **Cloud Provider**: AWS
- **Storage**: S3
- **Catalog**: AWS Glue
- **Compute**: Databricks
- **Orchestration**: Apache Airflow
- **IaC**: Terraform

### Data Engineering
- **Processing**: Apache Spark (PySpark)
- **Table Format**: Apache Iceberg
- **Quality**: Great Expectations
- **ML/AI**: Transformers, PyTorch

### Application
- **API**: FastAPI
- **Dashboard**: React (planned)
- **Authentication**: JWT (planned)

## Scalability

### Data Volume
- **Current**: ~10K posts/day, ~50K events/day
- **Target**: 100K posts/day, 500K events/day
- **Partitioning**: By date and wilaya_id
- **Compaction**: Weekly optimization

### Query Performance
- **Feed API**: < 100ms (indexed by segment_id)
- **Trends API**: < 200ms (pre-aggregated)
- **Admin API**: < 500ms (metadata tables)

### Cost Optimization
- Spot instances for batch processing
- Lifecycle policies (IA after 90 days, Glacier after 365 days)
- Query result caching
- Partition pruning

## Security

### Data Protection
- S3 encryption at rest (AES-256)
- VPC endpoints for S3 access
- IAM role-based access control
- No public bucket access

### API Security
- JWT authentication (planned)
- API key for admin operations
- Rate limiting
- CORS configuration

### Compliance
- Data retention policies
- User privacy controls
- Audit logging
- GDPR considerations

## Monitoring & Observability

### Metrics
- Pipeline execution times
- Data quality scores
- API latency
- Resource utilization

### Alerts
- Pipeline failures
- DQ check failures
- High toxicity content
- API errors

### Dashboards
- Databricks job monitoring
- Airflow UI
- CloudWatch metrics
- Custom admin dashboard

## Disaster Recovery

### Backup Strategy
- S3 versioning enabled
- Cross-region replication (optional)
- Iceberg time travel (7 days)
- Pipeline metadata retention

### Recovery Procedures
1. Identify failed partition
2. Run backfill pipeline for date range
3. Validate data quality
4. Re-run downstream dependencies

## Future Enhancements

1. **Real-time Processing**
   - Kafka streaming for real-time feeds
   - Structured Streaming for low-latency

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
