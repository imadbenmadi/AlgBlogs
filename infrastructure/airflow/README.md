# AlgBlogs Airflow Configuration

This directory contains Apache Airflow DAG definitions for orchestrating the AlgBlogs data pipelines.

## Apache Airflow — concise explanation

![Image](https://airflow.apache.org/docs/apache-airflow/stable/_images/diagram_basic_airflow_architecture.png)

![Image](https://airflow.apache.org/docs/apache-airflow/2.2.4/_images/arch-diag-basic.png)

![Image](https://airflow.apache.org/docs/apache-airflow/stable/_images/latest_only_with_trigger.png)

### What is Apache Airflow?

Apache Airflow is a **workflow orchestration tool**.
It is used to **schedule, run, monitor, and manage data pipelines** (ETL, ML pipelines, batch jobs, etc.).

Key idea:

-   You **define workflows as code (Python)**
-   Airflow **executes tasks in the right order**, with retries, logging, and monitoring

It **does not process data itself**.
It **orchestrates** tools like Spark, Flink, Databricks, SQL, Python scripts, APIs, etc.

---

### What is a DAG?

**DAG = Directed Acyclic Graph**

In Airflow, a DAG is:

-   A **workflow definition**
-   Written in **Python**
-   Describes **tasks + dependencies**

**Directed** → tasks have direction (A → B)
**Acyclic** → no infinite loops
**Graph** → tasks connected by dependencies

Example logic:

```
Extract data  →  Transform data  →  Load data
```

Each box = **Task**
Each arrow = **Dependency**

---

### DAG components (important)

-   **DAG**: the whole workflow
-   **Task**: one unit of work (Python, Bash, Spark job, SQL, etc.)
-   **Operator**: defines _how_ a task runs (PythonOperator, BashOperator, SparkSubmitOperator…)
-   **Scheduler**: decides _when_ tasks run
-   **Executor**: decides _where_ tasks run
-   **Web UI**: monitoring, logs, retries

---

### Why Airflow is used (real reasons)

-   Complex pipelines with **many dependencies**
-   **Retries & failure handling**
-   **Backfilling** (run past dates)
-   **Monitoring & observability**
-   Production-grade orchestration

Typical use cases:

-   Daily ETL pipelines
-   ML training + evaluation workflows
-   Data ingestion from APIs
-   Orchestrating Spark / Databricks / Flink jobs

---

### One-sentence summary

> **Airflow orchestrates workflows; DAGs define the workflow structure and dependencies in Python.**

---

---

---

---

---

## DAGs

### 1. daily_batch_pipeline

**Schedule**: Every 10 minutes by default (`*/10 * * * *`, configurable)  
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

# This repo uses a single env file at the repo root: ../../.env
# Docker Compose loads it automatically via `env_file` in docker-compose.yaml.

# Optional: configure Databricks integration (recommended)
# - DATABRICKS_HOST: e.g. https://dbc-xxxx.cloud.databricks.com
# - DATABRICKS_TOKEN: a Databricks PAT
# - DATABRICKS_NOTEBOOK_BASE_PATH: where notebooks live in your workspace
#   Typical Databricks Repos path:
#   /Repos/<your-email>/AlgBlogs
#
# PowerShell example:
# $env:DATABRICKS_HOST = "https://dbc-xxxx.cloud.databricks.com"
# $env:DATABRICKS_TOKEN = "dapi..."
# $env:DATABRICKS_NOTEBOOK_BASE_PATH = "/Repos/<you>/AlgBlogs"

# Initialize database + create admin user (admin/admin)
docker compose -f docker-compose.yaml up airflow-init

# Start scheduler + webserver
docker compose -f docker-compose.yaml up
```

Open Airflow UI:

-   http://localhost:8080 (login: `admin` / `admin`)

Note: on first startup (or after a reset), the webserver can take ~30–90s to become ready. If you see a transient “connection was closed unexpectedly”, wait a moment and retry, or poll the health endpoint until it returns 200:

```bash
curl -f http://localhost:8080/health
```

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

Runs automatically on its configured schedule (default: every 10 minutes). Can also be manually triggered:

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
