## How Airflow works in *this* platform (deep view)

Airflow here is **only the orchestrator**: it decides **when** to run the platform pipeline, **in what order**, with **retries/logging**, and it calls your actual compute code (Python pipeline functions and/or Databricks jobs).

From your README.md, there are two DAGs:

- `algblogs_daily_batch_pipeline` (scheduled every ~10 minutes by default)
- `algblogs_backfill_pipeline` (manual, runs a date range)

Those DAGs ultimately run the platform layers you documented in schemas:

`raw → staged → enriched → curated (+ data quality + metadata)`

---

## 1) What happens at runtime (Airflow internals, but practical)

### A. Scheduler parses DAG files
- The Airflow **scheduler** periodically loads every `*.py` under dags.
- Importing those Python files must define `DAG(...)` objects and tasks/operators.

### B. Scheduler creates a DAG Run
When the schedule triggers (or you click “Trigger DAG”):
- Airflow creates a **DagRun** record for that logical time window.
- It creates **TaskInstances** for each task in the DAG.

### C. Executor runs tasks, workers execute your code
- Each task instance is queued to an **executor** (Local/Celery/Kubernetes; in Docker Compose it’s commonly Local/Celery depending on the compose).
- A worker executes the operator:
  - If it’s a **PythonOperator**, it calls a Python callable in your repo.
  - If it’s a **Databricks operator**, it submits a job/notebook to Databricks.
  - Logs go to the Airflow UI.

### D. Dependencies enforce ordering
Your README’s dependency chain is essentially:

`raw_to_staged → enrichment → curated_products(trends, emotion, moderation, community_health) → curated_feed → data_quality_validation → record_pipeline_metadata`

Airflow ensures `enrichment` can’t start until `raw_to_staged` succeeded, etc.

---

## 2) What the DAG tasks usually call in *this repo*

Your README says the Docker Compose mounts the repo into the container so imports like `pipelines.utils.*` work. That strongly implies the DAG tasks import and call code under a pipelines package.

Typical patterns look like this (illustrative):

````python
from airflow.operators.python import PythonOperator
from pipelines.raw_to_staged import run as raw_to_staged_run

raw_to_staged = PythonOperator(
    task_id="raw_to_staged",
    python_callable=raw_to_staged_run,
    op_kwargs={"run_date": "{{ ds }}"},
)
````

or Databricks submission:

````python
from airflow.providers.databricks.operators.databricks import DatabricksSubmitRunOperator

enrichment = DatabricksSubmitRunOperator(
    task_id="enrichment",
    json={
        "notebook_task": {"notebook_path": "..."},
        "base_parameters": {"run_date": "{{ ds }}"},
    },
)
````

But I **cannot truthfully tell you the exact functions** being called until I read the actual DAG Python files in dags.

---

## 3) The fastest way to show exactly “which funcs it calls”

In VS Code (Windows terminal), run these from repo root:

````bash
cd e:\AlgBlogs
dir infrastructure\airflow\dags
````

Then search for the DAG IDs and operators:

````bash
cd e:\AlgBlogs
rg -n "algblogs_daily_batch_pipeline|algblogs_backfill_pipeline" infrastructure\airflow\dags
rg -n "PythonOperator|TaskGroup|Databricks" infrastructure\airflow\dags
````

### What I need from you
Attach (or paste) these files so I can walk task-by-task and function-by-function:
- `infrastructure/airflow/dags/*daily*` (the daily DAG file)
- `infrastructure/airflow/dags/*backfill*` (the backfill DAG file)
- Any referenced modules under pipelines that those DAGs import (Airflow will show the import paths in the DAG file)

Once you share them, I’ll map:
- each Airflow task → the exact callable / Databricks job
- input params (`ds`, `data_interval_start`, `dag_run.conf`)
- what tables each task reads/writes (raw/staged/enriched/curated)
- where retries/timeouts are set and how failures propagate