# AlgBlogs Intelligence Platform

Algerian community blogging platform — cloud-native with a full data engineering + DevOps stack.

## Quick Start (Developers)

**Requirements**: VS Code + Docker Desktop. Nothing else.

1. Clone this repo and open it in VS Code
2. VS Code asks: **"Reopen in Container"** — click it
3. Wait ~5 min for first-time build
4. Open 3 terminals inside the container:

```bash
devBackend    # FastAPI → http://localhost:8000
devFrontend   # Users UI → http://localhost:4200
devAdmin      # Admin UI → http://localhost:4201
```

Full setup guide: [explanation_md/02_developer_setup.md](explanation_md/02_developer_setup.md)

---

## Documentation

| File                                                                                             | Description                                            |
| ------------------------------------------------------------------------------------------------ | ------------------------------------------------------ |
| [explanation_md/01_architecture_and_overview.md](explanation_md/01_architecture_and_overview.md) | System architecture, AWS components, costs             |
| [explanation_md/02_developer_setup.md](explanation_md/02_developer_setup.md)                     | Dev container setup, aliases, DB restore, git workflow |
| [explanation_md/03_cicd_and_deployment.md](explanation_md/03_cicd_and_deployment.md)             | CI/CD pipelines, Terraform, backup/restore, monitoring |

---

## Architecture Overview

```
Developer (Windows)
  └── VS Code Dev Container (Ubuntu + Node + Python + nginx)
        ├── devFrontend  → localhost:4200 (Next.js Users UI)
        ├── devAdmin     → localhost:4201 (Next.js Admin Dashboard)
        ├── devBackend   → localhost:8000 (FastAPI)
        └── MongoDB      → localhost:27017

GitHub (protected branches)
  feature/* → PR → staging → PR → main
                      │               │
                      ▼               ▼
                 Staging EC2     Prod EC2 (t3.small, eu-central-1)
                                   └── MongoDB 3-node replica set
                                   └── ECR images (:latest)
                                   └── Daily S3 backups
```

## Data Architecture (Data Engineering Module)

```
RAW (Bronze)          STAGED (Silver)        CURATED (Gold)
├── posts             ├── posts_clean        ├── topic_trends_daily
├── comments          ├── comments_clean     ├── topic_emotion_daily
├── engagement_events ├── engagement_clean   ├── feed_candidates_daily
└── manual_events     └── manual_events_...  └── community_health_daily
```

### Technology Stack

- **Cloud Provider**: AWS (S3, Glue, IAM)
- **Processing**: Apache Spark on Databricks
- **Table Format**: Apache Iceberg with Glue Catalog
- **Orchestration**: Apache Airflow
- **API**: FastAPI with PySpark backend
- **ML/AI**: Transformers, PyTorch
- **Data Quality**: Spark-based validator (Great Expectations suites are reference artifacts)
- **IaC**: Terraform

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
├── data_quality/           # Reference DQ suites (Great Expectations JSON)
│   ├── expectations/       # DQ expectation suites
│   └── README.md
├── api/                    # REST API
│   ├── main.py            # FastAPI application
│   └── requirements.txt   # Python dependencies
├── admin_dashboard/        # Admin dashboard (Next.js)
└── docs/                   # Documentation
    ├── architecture.md    # Architecture documentation
    ├── runbook.md        # Operational runbook
    ├── data_lineage.md   # Data lineage tracking
    ├── security.md       # Security documentation
    └── costs.md          # Cost analysis
```

## Quick Start

### Prerequisites

- AWS Account with appropriate permissions
- Databricks workspace
- Python 3.10+
- Terraform 1.0+

### Local Dev (API + Both UIs)

run the FastAPI backend and both Next.js apps locally (without the full cloud stack):

```powershell
# From the repo root
./run_all.ps1

# Stop only the processes started by the launcher
./stop_all.ps1

# Optional: run a repeatable end-to-end smoke test
./smoke_test.ps1
```

This repo uses a single env file at the repo root:

- Copy `.env.example` → `.env`
- `run_all.ps1` loads `.env` automatically for API + both UIs

### 1. Infrastructure Setup

```bash
# Navigate to terraform directory
cd infrastructure/terraform

# IMPORTANT: terraform init uses an S3 backend and requires AWS credentials.
# On Windows, `.env` files are not auto-loaded into your shell.
# Either run `aws configure` (recommended) OR in PowerShell load your .env into env vars:
#   ./scripts/load_env.ps1 -Path .env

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

## Data Pipeline Flow

### Daily Batch Pipeline (Runs every 10 minutes by default)

The default schedule is configured in the Airflow DAG as `*/10 * * * *`.
If you want a true daily run (e.g. 2 AM), change `schedule_interval` in the DAG.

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
    - Data quality checks (custom validator; GE suites live in `data_quality/expectations`)
    - DQ report generation

6. **Metadata Recording** (5 min)
    - Pipeline metrics
    - Lineage tracking

## API Endpoints

### User Endpoints

- `GET /feed?user_id={id}` - Personalized feed
- `GET /trends?wilaya_id={id}` - Trending topics

### Admin Endpoints

- `GET /admin/pipelines/runs` - Pipeline execution history
- `POST /admin/pipelines/run` - Trigger pipeline
- `POST /admin/events` - Create manual event
- `GET /admin/moderation/queue` - Moderation queue

**API Documentation**: http://localhost:8000/docs

## Data Quality

Data quality checks run automatically as part of the pipeline:

- **Staged Layer**:
    - Null checks
    - Wilaya ID validation (1-58)
    - Duplicate detection
    - Event type validation

- **Curated Layer**:
    - Trend score ranges
    - Completeness checks
    - Referential integrity

Failed checks generate reports in `s3://algblogs-lakehouse-prod/dq-reports/`

## Monitoring

### Key Metrics

- Pipeline success rate
- Data quality pass rate
- Processing duration
- API latency
- Data volume

### Dashboards

- Airflow UI: http://localhost:8080
- Databricks Jobs: https://<workspace>.databricks.com/jobs
- API Docs: http://localhost:8000/docs

## Cost Analysis

### Current Scale (10K posts/day)

- **Monthly Cost**: $565/month (optimized)
- **Annual Cost**: $6,780/year

### Projected Scale (100K posts/day)

- **Monthly Cost**: $3,100/month
- **Annual Cost**: $37,200/year

See [docs/costs.md](docs/costs.md) for detailed analysis.

## Security

- **Encryption**: AES-256 at rest, TLS 1.2+ in transit
- **Access Control**: IAM role-based access
- **Secrets**: AWS Secrets Manager + Databricks Secrets
- **Auditing**: Comprehensive audit logging
- **Compliance**: GDPR-ready data handling

See [docs/security.md](docs/security.md) for details.

## Documentation

- [Architecture](docs/architecture.md) - System architecture and design
- [Operational Runbook](docs/runbook.md) - Day-to-day operations
- [Data Lineage](docs/data_lineage.md) - Data flow and transformations
- [Security](docs/security.md) - Security controls and compliance
- [Cost Analysis](docs/costs.md) - Cost breakdown and optimization

## Development

### Local Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r api/requirements.txt
pip install pyspark

# Run tests (when available)
pytest tests/
```

### Code Style

- Python: PEP 8
- SQL: Standard SQL formatting
- Documentation: Markdown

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

### Phase 1 (Q1 2024)

- [x] Infrastructure setup
- [x] Core pipelines
- [x] Data quality framework
- [x] Basic API

### Phase 2 (Q2 2024)

- [x] Admin dashboard
- [ ] Real-time streaming
- [ ] Advanced ML models
- [ ] Mobile API

### Phase 3 (Q3 2024)

- [ ] Multi-region deployment
- [ ] GraphQL API
- [ ] Advanced analytics
- [ ] Data marketplace

### Phase 4 (Q4 2024)

- [ ] Data mesh architecture
- [ ] Self-service platform
- [ ] Advanced AI features
- [ ] Global expansion

## License

Copyright © 2024 AlgBlogs. All rights reserved.

## Support

- **Email**: data-platform@algblogs.com
- **Slack**: #data-engineering
- **Documentation**: https://docs.algblogs.com

## Acknowledgments

- Apache Spark and Iceberg communities
- Databricks for platform support
- Algeria tech community
