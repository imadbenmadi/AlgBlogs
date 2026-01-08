# AlgBlogs Airflow Configuration

This directory contains Apache Airflow DAG definitions for orchestrating the AlgBlogs data pipelines.

## DAGs

### 1. daily_batch_pipeline

**Schedule**: Daily at 2 AM  
**Description**: Main production pipeline for daily batch processing

**Tasks**:

1. `raw_to_staged` - Clean and standardize raw data
2. `enrichment` - Apply emotion classification and topic normalization
3. `curated_products` (Task Group):
    - `trends` - Generate trend intelligence
    - `emotion` - Generate emotion analytics
    - `moderation` - Generate moderation flags
    - `community_health` - Generate community health KPIs
4. `curated_feed` - Generate feed candidates
5. `data_quality_validation` - Validate data quality
6. `record_pipeline_metadata` - Record pipeline metadata

### 2. backfill_pipeline

**Schedule**: Manual trigger only  
**Description**: Backfill historical data for specific date ranges

**Parameters** (passed via `dag_run.conf`):

-   `start_date` (required): Start date in YYYY-MM-DD format
-   `end_date` (required): End date in YYYY-MM-DD format

**Constraints**:

-   Maximum backfill range: 90 days
-   start_date must be before end_date

## Setup

### Prerequisites

-   Airflow 2.7+
-   Databricks provider: `apache-airflow-providers-databricks>=4.0.0`

### Running on Windows (recommended): Docker Compose

Airflow on Windows via `pip install apache-airflow` is often painful. The easiest way is Docker Desktop.

1. Install Docker Desktop (WSL2 backend recommended)
2. Start Airflow:

```bash
cd infrastructure/airflow

# Optional: configure Databricks integration (recommended)
# - DATABRICKS_HOST: e.g. https://dbc-xxxx.cloud.databricks.com
# - DATABRICKS_TOKEN: a Databricks PAT
# - DATABRICKS_NOTEBOOK_BASE_PATH: where notebooks live in your workspace
#   Example if you imported this repo into Workspace:
#   /Workspace/Users/<you>/Algblogs
#
# PowerShell example:
# $env:DATABRICKS_HOST = "https://dbc-xxxx.cloud.databricks.com"
# $env:DATABRICKS_TOKEN = "dapi..."
# $env:DATABRICKS_NOTEBOOK_BASE_PATH = "/Workspace/Users/<you>/Algblogs"

# Initialize database + create admin user (admin/admin)
docker compose -f docker-compose.yaml up airflow-init

# Start scheduler + webserver
docker compose -f docker-compose.yaml up
```

Open Airflow UI:

-   http://localhost:8080 (login: `admin` / `admin`)

If `DATABRICKS_HOST` and `DATABRICKS_TOKEN` are set, `airflow-init` will also create the Airflow connection `databricks_default` automatically.

To stop:

```bash
docker compose -f docker-compose.yaml down
```

This compose file mounts:

-   `infrastructure/airflow/dags` into the container DAGs folder
-   the repo root into `/opt/airflow/algblogs` so PythonOperator imports like `pipelines.utils.*` work

### Installation

```bash
pip install apache-airflow==2.7.0
pip install apache-airflow-providers-databricks>=4.0.0
```

### Configuration

1. **Configure Databricks Connection**

In Airflow UI:

-   Go to Admin → Connections
-   Create new connection:
    -   Connection ID: `databricks_default`
    -   Connection Type: `Databricks`
    -   Host: `https://<databricks-workspace>.cloud.databricks.com`
    -   Login: Your Databricks token
    -   Extra: `{"token": "your-databricks-token"}`

2. **Set Environment Variables**

```bash
export AIRFLOW_HOME=/path/to/airflow
export AIRFLOW__CORE__DAGS_FOLDER=/home/runner/work/AlgBlogs/AlgBlogs/infrastructure/airflow/dags
export AIRFLOW__CORE__LOAD_EXAMPLES=False
```

3. **Initialize Airflow**

```bash
airflow db init
airflow users create \
    --username admin \
    --firstname Admin \
    --lastname User \
    --role Admin \
    --email admin@algblogs.com
```

### Running

```bash
# Start web server
airflow webserver --port 8080

# Start scheduler (in another terminal)
airflow scheduler
```

## Triggering DAGs

### Daily Pipeline (Auto)

Runs automatically at 2 AM daily. Can also be manually triggered:

```bash
airflow dags trigger algblogs_daily_batch_pipeline
```

### Backfill Pipeline (Manual)

```bash
airflow dags trigger algblogs_backfill_pipeline \
  --conf '{"start_date": "2024-01-01", "end_date": "2024-01-07"}'
```

Or via API:

```bash
curl -X POST \
  http://localhost:8080/api/v1/dags/algblogs_backfill_pipeline/dagRuns \
  -H 'Content-Type: application/json' \
  -d '{
    "conf": {
      "start_date": "2024-01-01",
      "end_date": "2024-01-07"
    }
  }'
```

## Monitoring

-   **Web UI**: http://localhost:8080
-   **Task Logs**: Available in Airflow UI under each task instance
-   **Email Alerts**: Configured for failures (update email addresses in DAG default_args)

## Best Practices

1. **Testing**: Test DAGs locally before deploying to production
2. **Retries**: Configured with 2 retries and 5-minute delay
3. **Timeouts**: 2-hour execution timeout for main pipeline
4. **Concurrency**: Max 1 active run to prevent overlapping executions
5. **Backfills**: Limited to 90 days to prevent resource exhaustion
