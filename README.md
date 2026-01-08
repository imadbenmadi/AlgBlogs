# AlgBlogs Intelligence Platform

A cloud-native data engineering system that powers user-facing feeds, administrative operations, and analytics reporting for the AlgBlogs platform.

## Overview

The AlgBlogs Intelligence Platform implements the complete data lifecycle: **Ingestion → Processing → Data Quality → Lineage/Metadata → Delivery as Data Product**.

### Key Features

-   **Personalized User Feeds**: Multi-factor ranking based on trends, geo-relevance, and content safety
-   **Trend Intelligence**: Event-based and organic trend detection across Algeria's 58 wilayas
-   **Emotion Analytics**: ML-powered emotion classification and narrative tracking
-   **Content Moderation**: Automated toxicity detection and moderation queue
-   **Community Health**: Real-time KPIs for platform health and user engagement
-   **Admin Dashboard**: Pipeline management, manual event creation, and monitoring

## Architecture

### Medallion Architecture (Bronze/Silver/Gold)

```
RAW (Bronze)          STAGED (Silver)        CURATED (Gold)
├── posts             ├── posts_clean        ├── topic_trends_daily
├── comments          ├── comments_clean     ├── topic_emotion_daily
├── engagement_events ├── engagement_clean   ├── feed_candidates_daily
└── manual_events     └── manual_events_...  ├── moderation_flags
                                             └── community_health_daily
```

### Technology Stack

**Backend:**
-   **Cloud Provider**: AWS (S3, Glue, IAM)
-   **Processing**: Apache Spark on Databricks
-   **Table Format**: Apache Iceberg with Glue Catalog
-   **Orchestration**: Apache Airflow
-   **API**: FastAPI with PySpark backend
-   **ML/AI**: Transformers, PyTorch
-   **Data Quality**: Great Expectations
-   **IaC**: Terraform

**Frontend:**
-   **Framework**: Next.js 14+ with App Router
-   **Language**: TypeScript
-   **Styling**: Tailwind CSS v4
-   **UI Components**: shadcn/ui
-   **Data Fetching**: TanStack Query
-   **State Management**: Zustand
-   **Charts**: Recharts (admin dashboard)
-   **Forms**: React Hook Form + Zod

## Repository Structure

```
AlgBlogs/
├── infrastructure/           # Infrastructure as Code
│   ├── terraform/           # AWS resource provisioning
│   ├── databricks/          # Databricks workspace config
│   └── airflow/             # Airflow DAG definitions
├── pipelines/               # Data processing pipelines
│   ├── raw_to_staged/      # Cleaning and standardization
│   ├── enrichment/         # ML enrichment (emotion, topics)
│   ├── curated/            # Data product generation
│   └── utils/              # Shared utilities
├── schemas/                 # Data schemas
│   ├── raw/                # Raw layer schemas
│   ├── staged/             # Staged layer schemas
│   └── curated/            # Curated layer schemas
├── data_quality/           # Great Expectations config
│   ├── expectations/       # DQ expectation suites
│   └── checkpoints/        # DQ checkpoints
├── api/                    # REST API
│   ├── main.py            # FastAPI application
│   └── requirements.txt   # Python dependencies
├── web/                    # User Website (Next.js)
│   ├── app/               # Next.js app directory
│   ├── components/        # React components
│   └── lib/               # Utilities and API client
├── admin-dashboard/        # Admin Dashboard (Next.js)
│   ├── app/               # Next.js app directory
│   ├── components/        # React components
│   └── lib/               # Utilities and API client
├── shared/                 # Shared code
│   ├── types/             # TypeScript type definitions
│   ├── utils/             # Shared utilities
│   └── data/              # Static data (wilayas)
└── docs/                   # Documentation
    ├── architecture.md    # Architecture documentation
    ├── runbook.md        # Operational runbook
    ├── data_lineage.md   # Data lineage tracking
    ├── security.md       # Security documentation
    └── costs.md          # Cost analysis
```

## Quick Start

### Prerequisites

-   AWS Account with appropriate permissions
-   Databricks workspace
-   Python 3.11+
-   Terraform 1.0+

### 1. Infrastructure Setup

```bash
# Navigate to terraform directory
cd infrastructure/terraform

# Initialize Terraform
terraform init

# Plan infrastructure
terraform plan -var="environment=prod"

# Apply infrastructure
terraform apply -var="environment=prod"
```

### 2. Databricks Configuration

```bash
# Upload initialization script
aws s3 cp infrastructure/databricks/init_cluster.sh \
  s3://algblogs-lakehouse-prod/scripts/init_cluster.sh


windows : aws s3 cp .\infrastructure\databricks\init_cluster.sh s3://algblogs-lakehouse-prod/scripts/init_cluster.sh


# Create Databricks secrets
# Configure Databricks CLI authentication (Databricks CLI v0.2+)
# Requires: DATABRICKS_HOST (workspace URL) and a Personal Access Token (PAT)
databricks auth login --host https://dbc-1756db7f-01ac.cloud.databricks.com
# Create a secrets scope
databricks secrets create-scope algblogs-prod

# Store AWS credentials (avoid pasting secrets in terminals you don't trust)
databricks secrets put-secret algblogs-prod aws_access_key
databricks secrets put-secret algblogs-prod aws_secret_key
```

### 3. Airflow Setup

```bash
# Recommended on Windows: run Airflow via Docker Compose
cd infrastructure/airflow

# Initialize database + create admin user (admin/admin)
docker compose -f docker-compose.yaml up airflow-init

# Start scheduler + webserver
docker compose -f docker-compose.yaml up

# Airflow UI: http://localhost:8080

```

### 4. Run Pipelines

```bash
# Trigger daily pipeline (when running Airflow via Docker Compose)
cd infrastructure/airflow
docker compose -f docker-compose.yaml exec airflow-webserver airflow dags trigger algblogs_daily_batch_pipeline

# Or via API
curl -X POST "http://localhost:8080/api/v1/dags/algblogs_daily_batch_pipeline/dagRuns"
```

### 5. Start API

```bash
# Install dependencies (use a virtualenv to avoid conflicts with Airflow/other global packages)
cd api
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt

# Start API server
uvicorn main:app --host 0.0.0.0 --port 8000
```

### 6. Start User Website

```bash
# Navigate to web directory
cd web

# Install dependencies
npm install

# Copy environment file
cp .env.example .env.local

# Start development server
npm run dev

# User website: http://localhost:3000
```

### 7. Start Admin Dashboard

```bash
# Navigate to admin dashboard directory
cd admin-dashboard

# Install dependencies
npm install

# Copy environment file
cp .env.example .env.local

# Start development server (on different port)
npm run dev -- --port 3001

# Admin dashboard: http://localhost:3001
```

## Data Pipeline Flow

### Daily Batch Pipeline (Runs at 2 AM)

1. **Raw to Staged** (30 min)

    - Schema enforcement
    - Deduplication
    - Timestamp normalization
    - Wilaya enrichment

2. **Enrichment** (45 min)

    - Emotion classification (ML)
    - Topic normalization

3. **Curated Products** (30 min, parallel)

    - Trend intelligence
    - Emotion analytics
    - Content moderation
    - Community health KPIs

4. **Feed Generation** (15 min)

    - Multi-factor scoring
    - Segment-based ranking

5. **Data Quality** (15 min)

    - Great Expectations checks
    - DQ report generation

6. **Metadata Recording** (5 min)
    - Pipeline metrics
    - Lineage tracking

## API Endpoints

### User Endpoints

-   `GET /feed?user_id={id}` - Personalized feed
-   `GET /trends?wilaya_id={id}` - Trending topics

### Admin Endpoints

-   `GET /admin/pipelines/runs` - Pipeline execution history
-   `POST /admin/pipelines/run` - Trigger pipeline
-   `POST /admin/events` - Create manual event
-   `GET /admin/moderation/queue` - Moderation queue

**API Documentation**: http://localhost:8000/docs

## Frontend Applications

### User Website (`/web`)

Modern, responsive web application for AlgBlogs users.

**Features:**
- Personalized feed with infinite scroll
- Trending topics and posts
- Content discovery
- User profiles and settings
- Authentication (login/register)
- SEO optimized with sitemap and robots.txt

**Tech Stack:**
- Next.js 14+ with App Router
- TypeScript
- Tailwind CSS + shadcn/ui
- TanStack Query for data fetching
- Responsive design (mobile-first)

**Pages:**
- `/` - Home feed
- `/trending` - Trending topics
- `/explore` - Discover content
- `/login` - Sign in
- `/register` - Create account

See [web/README.md](web/README.md) for detailed setup instructions.

### Admin Dashboard (`/admin-dashboard`)

Control panel for platform administrators.

**Features:**
- Pipeline management and monitoring
- Manual events creation and management
- Content moderation queue
- Analytics dashboards (planned)
- Data quality monitoring (planned)
- User management (planned)

**Tech Stack:**
- Next.js 14+ with App Router
- TypeScript
- Tailwind CSS + shadcn/ui
- TanStack Query + TanStack Table
- Recharts for data visualization

**Pages:**
- `/` - Dashboard overview
- `/pipelines` - Pipeline management
- `/events` - Manual events
- `/moderation` - Moderation queue

See [admin-dashboard/README.md](admin-dashboard/README.md) for detailed setup instructions.

## Data Quality

Data quality checks run automatically as part of the pipeline:

-   **Staged Layer**:

    -   Null checks
    -   Wilaya ID validation (1-58)
    -   Duplicate detection
    -   Event type validation

-   **Curated Layer**:
    -   Trend score ranges
    -   Completeness checks
    -   Referential integrity

Failed checks generate reports in `s3://algblogs-lakehouse-prod/dq-reports/`

## Monitoring

### Key Metrics

-   Pipeline success rate
-   Data quality pass rate
-   Processing duration
-   API latency
-   Data volume

### Dashboards

-   Airflow UI: http://localhost:8080
-   Databricks Jobs: https://<workspace>.databricks.com/jobs
-   API Docs: http://localhost:8000/docs

## Cost Analysis

### Current Scale (10K posts/day)

-   **Monthly Cost**: $565/month (optimized)
-   **Annual Cost**: $6,780/year

### Projected Scale (100K posts/day)

-   **Monthly Cost**: $3,100/month
-   **Annual Cost**: $37,200/year

See [docs/costs.md](docs/costs.md) for detailed analysis.

## Security

-   **Encryption**: AES-256 at rest, TLS 1.2+ in transit
-   **Access Control**: IAM role-based access
-   **Secrets**: AWS Secrets Manager + Databricks Secrets
-   **Auditing**: Comprehensive audit logging
-   **Compliance**: GDPR-ready data handling

See [docs/security.md](docs/security.md) for details.

## Documentation

-   [Architecture](docs/architecture.md) - System architecture and design
-   [Operational Runbook](docs/runbook.md) - Day-to-day operations
-   [Data Lineage](docs/data_lineage.md) - Data flow and transformations
-   [Security](docs/security.md) - Security controls and compliance
-   [Cost Analysis](docs/costs.md) - Cost breakdown and optimization

## Development

### Local Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r api/requirements.txt
pip install pyspark great-expectations

# Run tests (when available)
pytest tests/
```

### Code Style

-   Python: PEP 8
-   SQL: Standard SQL formatting
-   Documentation: Markdown

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Troubleshooting

### Common Issues

**Pipeline Failure:**

```bash
# View logs
airflow tasks logs algblogs_daily_batch_pipeline <task_id> <date>

# Retry failed task
airflow tasks clear algblogs_daily_batch_pipeline -t <task_id> -s <date> -e <date>
```

**Data Quality Failure:**

```bash
# Download DQ report
aws s3 cp s3://algblogs-lakehouse-prod/dq-reports/<table>/<date>/ ./dq-report/ --recursive
```

**API Issues:**

```bash
# Check API health
curl http://localhost:8000/

# View logs
docker logs algblogs-api
```

See [docs/runbook.md](docs/runbook.md) for detailed troubleshooting.

## Roadmap

### Phase 1 (Q1 2024) ✅

-   [x] Infrastructure setup
-   [x] Core pipelines
-   [x] Data quality framework
-   [x] Basic API
-   [x] User Website (Next.js)
-   [x] Admin Dashboard (Next.js)

### Phase 2 (Q2 2024)

-   [ ] Real-time streaming
-   [ ] Advanced ML models
-   [ ] Mobile API
-   [ ] Full authentication system
-   [ ] Advanced analytics features

### Phase 3 (Q3 2024)

-   [ ] Multi-region deployment
-   [ ] GraphQL API
-   [ ] Advanced analytics
-   [ ] Data marketplace

### Phase 4 (Q4 2024)

-   [ ] Data mesh architecture
-   [ ] Self-service platform
-   [ ] Advanced AI features
-   [ ] Global expansion

## License

Copyright © 2024 AlgBlogs. All rights reserved.

## Support

-   **Email**: data-platform@algblogs.com
-   **Slack**: #data-engineering
-   **Documentation**: https://docs.algblogs.com

## Acknowledgments

-   Apache Spark and Iceberg communities
-   Databricks for platform support
-   Algeria tech community
