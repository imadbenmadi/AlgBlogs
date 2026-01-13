# AlgBlogs Intelligence Platform — Complete System

## Overview

A production-ready cloud-native data engineering platform for Algeria's premier blogging community, featuring:

-   **Modern User Website** (Next.js 14 + TypeScript)
-   **Admin Dashboard** (Next.js 14 + Data Seeding)
-   **FastAPI Backend** (Authentication + Data Generation)
-   **Data Pipelines** (Databricks Spark)
-   **Orchestration** (Airflow Docker)
-   **Lakehouse** (S3 + Iceberg)
-   **Infrastructure as Code** (Terraform)

## Quick Start Guide

### 1. API Backend

```bash
cd api

# Use the enhanced API with data seeding
The canonical FastAPI entrypoint is `api/main.py` (the launcher runs `uvicorn main:app` from the `api/` folder).

# Install dependencies
pip install -r requirements.txt

# Set environment variables (use your AWS credentials)
export AWS_ACCESS_KEY_ID="your-key"
export AWS_SECRET_ACCESS_KEY="your-secret"

# Run API
python main.py
# API will be available at http://localhost:8000
# Docs at http://localhost:8000/docs
```

### 2. User Website

```bash
cd users_ui

# Install dependencies
npm install

# Start development server
npm run dev
# Website at http://localhost:3000
```

### 3. Admin Dashboard

```bash
cd admin_dashboard

# Install dependencies
npm install

# Start development server
npm run dev
# Dashboard at http://localhost:3001
```

### 4. Airflow (Data Pipelines)

```bash
cd infrastructure/airflow

# Ensure .env file exists with your Databricks credentials
# Start Airflow via Docker Compose
docker-compose up -d

# Access Airflow UI at http://localhost:8080
# Username: admin / Password: admin

> Note: The primary DAG `algblogs_daily_batch_pipeline` is configured to run every 10 minutes.
> You can also trigger it any time from the Admin Dashboard → Pipeline Control.
```

## Seeding Test Data

1. Start the API backend (step 1 above)
2. Open Admin Dashboard (http://localhost:3001)
3. Navigate to **Data Seeding** page
4. Configure seeding parameters:

    - **Users**: 100 (generates random users across all 58 wilayas)
    - **Posts per User**: 5 (total: 500 posts)
    - **Comments per Post**: 3 (total: 1500 comments)
    - **Engagement Multiplier**: 2.0 (views, upvotes, etc.)

5. Click **"Generate Random Data"**

    - Data is generated with realistic:
        - Algerian wilaya distribution
        - Arabic/French/English content
        - Topics (politics, sports, tech, etc.)
        - Timestamps (last 30 days)
        - Engagement patterns

6. Data is written to S3 raw buckets:

    - `s3://algblogs-lakehouse-prod/raw/posts/seed_TIMESTAMP.jsonl`
    - `s3://algblogs-lakehouse-prod/raw/comments/seed_TIMESTAMP.jsonl`
    - `s3://algblogs-lakehouse-prod/raw/engagement_events/seed_TIMESTAMP.jsonl`

7. Trigger Data Pipeline:

    - Go to **Pipeline Control** in Admin Dashboard
    - OR use Airflow UI to trigger `algblogs_daily_batch_pipeline`
    - Pipeline processes raw → staged → curated

8. Verify Results:
    - Check S3 for staged/curated outputs
    - View analytics in Admin Dashboard
    - Browse posts on User Website feed

## Reset / Bootstrap / Demo Scripts (Windows)

These scripts are intentionally explicit and safe-by-default.

### 1) Create / update admin credentials

Writes `ADMIN_EMAIL`, `ADMIN_PASSWORD`, and `JWT_SECRET` into your root `.env`.

```powershell
pwsh -File .\scripts\bootstrap_admin.ps1 -Email "admin@algblogs.local" -Force
```

Restart the API after changing `.env` (the launcher reloads env on start).

### 2) Seed demo data (e.g. 100 users × 20 posts)

Calls the API endpoints:

-   `POST /admin/auth/login`
-   `POST /admin/seed`

```powershell
pwsh -File .\scripts\seed_demo_data.ps1 -Users 100 -PostsPerUser 20 -CommentsPerPost 3 -EngagementMultiplier 1.5 -ShowAnalyticsSample
```

If AWS credentials are configured for the API, the seed writes to S3 (`s3://.../raw/...`). Otherwise it writes into `local_seed/raw/`.

### 3) Delete all data (local + optional S3 + optional Databricks)

This is destructive and requires an explicit confirmation string.

Local-only reset:

```powershell
pwsh -File .\scripts\reset_all.ps1 -ConfirmText DELETE-ALL
```

Include S3 prefixes cleanup:

```powershell
pwsh -File .\scripts\reset_all.ps1 -ConfirmText DELETE-ALL -IncludeS3 -S3Bucket algblogs-lakehouse-prod
```

Include Databricks table drops (requires Databricks CLI + `DATABRICKS_WAREHOUSE_ID`):

```powershell
pwsh -File .\scripts\reset_all.ps1 -ConfirmText DELETE-ALL -IncludeDatabricks -DatabricksWarehouseId $env:DATABRICKS_WAREHOUSE_ID
```

Dry-run (prints what would be deleted):

```powershell
pwsh -File .\scripts\reset_all.ps1 -ConfirmText DELETE-ALL -DryRun -IncludeS3 -IncludeDatabricks
```

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Users (Web + Mobile)                  │
└────────┬─────────────────────────────────┬──────────────┘
         │                                   │
    ┌────▼────┐                        ┌───▼───────┐
    │  User   │                        │   Admin   │
    │ Website │                        │ Dashboard │
    │(Next.js)│                        │ (Next.js) │
    └────┬────┘                        └─────┬─────┘
         │                                    │
         └───────────┬───────────────────────┘
                     │
              ┌──────▼─────────┐
              │   FastAPI      │
              │   Backend      │
              │ (Auth + Seed)  │
              └──────┬─────────┘
                     │
         ┌───────────┼───────────────┐
         │           │               │
    ┌────▼────┐ ┌───▼────┐   ┌─────▼─────┐
    │   S3    │ │Airflow │   │ Databricks│
    │Lakehouse│ │ (Orch) │   │  (Spark)  │
    └─────────┘ └────────┘   └───────────┘
         │
         │ raw → staged → curated
         │
    ┌────▼────────────┐
    │ Iceberg Tables  │
    │  (Glue Catalog) │
    └─────────────────┘
```

## Project Structure

```
AlgBlogs/
├── users_ui/                    # User-facing Next.js website
│   ├── src/
│   │   ├── app/                # Next.js 14 App Router pages
│   │   ├── components/         # React components
│   │   ├── lib/                # API client, utilities
│   │   └── types/              # TypeScript types
│   └── package.json
│
├── admin_dashboard/            # Admin Next.js dashboard
│   ├── src/
│   │   ├── app/
│   │   │   ├── seed/           # Data seeding page
│   │   │   ├── pipelines/      # Pipeline control
│   │   │   ├── events/         # Manual events
│   │   │   └── trends/         # Analytics
│   │   └── components/
│   └── package.json
│
├── api/                        # FastAPI backend
│   ├── main.py                 # Canonical API entrypoint (FastAPI app)
│   ├── main.py                 # Original API
│   └── requirements.txt
│
├── pipelines/                  # Databricks notebooks
│   ├── raw_to_staged/          # Cleaning & standardization
│   ├── enrichment/             # Emotion, topics
│   └── curated/                # Data products
│
├── schemas/                    # Iceberg table schemas
│   ├── raw/
│   ├── staged/
│   ├── enriched/
│   └── curated/
│
├── infrastructure/
│   ├── airflow/                # Docker Compose + DAGs
│   ├── databricks/             # Workspace config
│   └── terraform/              # AWS resources (S3, IAM)
│
└── docs/                       # Architecture, runbooks
    ├── architecture.md
    ├── runbook.md
    └── security.md
```

## Key Features

### User Website

-   SEO-optimized Next.js 14 (App Router)
-   User authentication (register/login)
-   Personalized feed with multi-factor ranking
-   Real-time trending topics
-   Wilaya-aware content filtering
-   Engagement tracking (views, upvotes, comments)
-   Modern UI (Tailwind CSS + Framer Motion)

### Admin Dashboard

-   **Data Seeding Tool** (generate 100s of test users/posts)
-   Pipeline control (trigger runs, view status)
-   Manual event management (football, politics, local)
-   Trends analytics visualization
-   Moderation queue
-   Platform health metrics

### Backend API

-   Authentication (JWT-style tokens)
-   **Random data generation** (users, posts, comments, engagement)
-   **S3 data seeding** (write JSONL to raw buckets)
-   Feed endpoints (personalized ranking)
-   Trends API (event + organic)
-   Engagement tracking
-   Admin operations

### Data Pipeline

-   Medallion architecture (raw → staged → curated)
-   Apache Iceberg tables
-   Unity Catalog integration
-   Serverless Databricks compute
-   Spark-based data quality validation (Great Expectations suites exist as reference artifacts)
-   Airflow orchestration

## Testing End-to-End

### Complete Flow Test:

1. **Seed Data** (Admin Dashboard)

    - Generate 100 users, 500 posts
    - Data written to S3 raw

2. **Run Pipeline** (Airflow)

    - Trigger `algblogs_daily_batch_pipeline`
    - raw → staged (cleaning)
    - staged → enriched (emotion, topics)
    - enriched → curated (trends, feed)

3. **View Results** (User Website)

    - Browse personalized feed
    - See trending topics by wilaya
    - Click posts, add comments
    - Track engagement

4. **Monitor** (Admin Dashboard)
    - View pipeline run status
    - Check data quality results
    - Review moderation queue
    - Analyze trends

## Environment Variables

This repo uses a **single env file at the repo root** (`.env`).
Copy `.env.example` → `.env` and then run `./run_all.ps1`.

### API (.env or environment)

```bash
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
AWS_REGION=eu-central-1
```

### User Website (root .env)

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=your-secret-key
```

### Admin Dashboard (root .env)

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### Airflow (root .env)

```bash
DATABRICKS_HOST=https://dbc-xxx.cloud.databricks.com
DATABRICKS_TOKEN=dapiXXXXX
DATABRICKS_NOTEBOOK_BASE_PATH=/Repos/your-email/AlgBlogs
```

## Dependencies

-   Node.js 18+
-   Python 3.10+
-   Docker & Docker Compose
-   AWS Account (S3, IAM)
-   Databricks Workspace
-   Terraform (optional)

## For Academic Review

This project demonstrates:

1. **Multiple Data Sources**: Posts, comments, engagement events, manual events
2. **Analytical Goal**: Trend detection, geo-aware feeds, emotion analytics
3. **Cloud Platform**: AWS S3, Databricks, Glue Catalog
4. **Orchestration**: Airflow with Databricks integration
5. **Data Quality**: Data quality checks (GE suites are included as reference)
6. **Lineage & Metadata**: Pipeline run tracking, documented lineage
7. **Open Table Format**: Apache Iceberg
8. **Reproducibility**: Complete runbook, Docker Compose, seed data tool
9. **Data Products**: User feed, trends API, moderation queue, analytics

## Additional Documentation

-   [Architecture Overview](docs/architecture.md)
-   [Operational Runbook](docs/runbook.md)
-   [Security Guidelines](docs/security.md)
-   [Cost Analysis](docs/costs.md)
-   [Data Lineage](docs/data_lineage.md)

## Contributing

This is a semester project for data engineering coursework. For questions or collaboration:

-   Documentation: See `docs/` folder
-   Issues: Open GitHub issue
-   Email: Contact project maintainer

## License

Academic project for educational purposes.

---

**AlgBlogs Intelligence Platform** — Powering Algeria's Digital Community
