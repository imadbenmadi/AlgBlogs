# AlgBlogs Intelligence Platform — Project Requirements Traceability

This document maps the **course project requirements** (ingestion → processing → quality → lineage/metadata → delivery) to concrete evidence in this repository, and answers: **did we fulfill it? where did we fulfill it?**

It is written as technical documentation (not a CV pitch).

---

## 0) One-page summary

-   **Cloud provider:** AWS (non-Azure end-to-end)
-   **Storage:** S3 medallion layout: `raw/ → staged/ → curated/` (+ `dq-reports/`, + metadata)
-   **Compute:** Databricks (Spark) notebooks/jobs
-   **Catalog:** AWS Glue Catalog (and Databricks Unity Catalog considerations are documented)
-   **Orchestration:** Airflow (Docker, DAGs triggering Databricks jobs)
-   **Open table format:** Apache Iceberg
-   **Data quality:** Implemented as Spark-based checks + report artifact; Great Expectations suites exist as reference (see “DQ” section below)
-   **Serving:** FastAPI endpoints + Admin Dashboard (Next.js) + User Website (Next.js)

High-level architecture and runbook already exist:

-   Architecture: [docs/architecture.md](docs/architecture.md)
-   Runbook: [docs/runbook.md](docs/runbook.md)
-   Security: [docs/security.md](docs/security.md)
-   Costs: [docs/costs.md](docs/costs.md)
-   Data lineage: [docs/data_lineage.md](docs/data_lineage.md)

---

## 1) Professor requirement matrix (Fulfilled? / Where)

Legend:

-   ✅ **Fulfilled**: implemented and runnable using repo runbook/scripts.
-   🟡 **Partially fulfilled**: mostly present, but one rubric detail is missing or implemented in a simplified way.
-   ❌ **Not fulfilled**: not implemented in this repo.

### 1.1 End-to-end lifecycle (ingestion → processing → quality → lineage/metadata → delivery)

| Lifecycle stage          | Status | Evidence (where in repo)                                                                                                                                                                                                                               | Notes                                                                                                                                                                  |
| ------------------------ | -----: | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Ingestion                |     ✅ | [api/main.py](api/main.py), [scripts/seed_demo_data.ps1](scripts/seed_demo_data.ps1), [PROJECT_GUIDE.md](PROJECT_GUIDE.md)                                                                                                                             | API can generate/write raw events to S3 or local fallback (`local_seed/`). Manual events are an additional “raw source” via admin endpoints.                           |
| Processing               |     ✅ | [pipelines/raw_to_staged/](pipelines/raw_to_staged/), [pipelines/enrichment/](pipelines/enrichment/), [pipelines/curated/](pipelines/curated/)                                                                                                         | Spark pipelines implement cleaning, enrichment, and curated data products.                                                                                             |
| Quality                  |     🟡 | [pipelines/utils/data_quality.py](pipelines/utils/data_quality.py), [pipelines/data_quality/main.py](pipelines/data_quality/main.py), [data_quality/expectations/](data_quality/expectations/)                                                         | The _executed_ DQ checks are Spark DataFrame checks (custom validator). Great Expectations expectation suites exist as reference, but are not the runtime engine here. |
| Lineage/Metadata         |     ✅ | [pipelines/utils/metadata.py](pipelines/utils/metadata.py), [pipelines/metadata/main.py](pipelines/metadata/main.py), [docs/data_lineage.md](docs/data_lineage.md), [schemas/curated/pipeline_runs_schema.py](schemas/curated/pipeline_runs_schema.py) | Metadata table `algblogs_catalog.metadata.pipeline_runs` is written; repo docs describe lineage.                                                                       |
| Delivery as data product |     ✅ | [api/main.py](api/main.py), [admin_dashboard/src/app/](admin_dashboard/src/app/), [users_ui/src/app/](users_ui/src/app/), [api/README.md](api/README.md)                                                                                               | Curated datasets are served via API endpoints and visualized in admin/user UIs.                                                                                        |

---

## 2) Task Breakdown mapping (course checklist)

### 2.1 Choose and acquire a sample dataset & problem statement

| Requirement                                               | Status | Evidence                                                                                                                                                                                 | Notes                                                                                                                                                                                                             |
| --------------------------------------------------------- | -----: | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Public dataset                                            |   / 🟡 | (No explicit public dataset ingestion module documented)                                                                                                                                 | The repo primarily uses **synthetic / seeded** app-like data (useful for demos) written to S3 or `local_seed/`. If your professor strictly requires a _public_ dataset, add one (see “Gaps & recommended fixes”). |
| ≥2 raw sources                                            |     ✅ | [PROJECT_GUIDE.md](PROJECT_GUIDE.md), [api/main.py](api/main.py), [pipelines/raw_to_staged/main.py](pipelines/raw_to_staged/main.py)                                                     | Raw sources include posts, comments, engagement events, and manual events. There is also `analytics_events` pipeline support.                                                                                     |
| Clear analytical goal (daily KPIs, trend detection, etc.) |     ✅ | [docs/architecture.md](docs/architecture.md), [pipelines/curated/trends.py](pipelines/curated/trends.py), [pipelines/curated/community_health.py](pipelines/curated/community_health.py) | Goals: trend detection (event + organic), emotion analytics, community health KPIs, moderation metrics, feed candidate generation.                                                                                |
| Document schema, volume, cadence                          |     ✅ | [docs/architecture.md](docs/architecture.md), [docs/data_lineage.md](docs/data_lineage.md), [schemas/](schemas/)                                                                         | Schemas are explicit in `schemas/`. Docs describe cadence and layers.                                                                                                                                             |
| Privacy/ethics notes                                      |   / 🟡 | [docs/security.md](docs/security.md)                                                                                                                                                     | Security + data handling is documented. If you need explicit “ethics” section for the rubric, add a short subsection (PII, bias, content moderation impact).                                                      |

### 2.2 Provision a cloud data platform (IaC optional)

| Requirement                                             | Status | Evidence                                                                                                                                                                                                                                                                                                   | Notes                                                                                                            |
| ------------------------------------------------------- | -----: | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| Storage: raw → staged → curated                         |     ✅ | [docs/architecture.md](docs/architecture.md), [infrastructure/terraform/README.md](infrastructure/terraform/README.md)                                                                                                                                                                                     | Medallion layout explicitly documented.                                                                          |
| Compute: batch runtime (Spark/Databricks)               |     ✅ | [pipelines/](pipelines/), [infrastructure/databricks/](infrastructure/databricks/), [docs/architecture.md](docs/architecture.md)                                                                                                                                                                           | Spark notebooks are Databricks-compatible.                                                                       |
| Orchestration: scheduler (Airflow)                      |     ✅ | [infrastructure/airflow/dags/daily_batch_pipeline.py](infrastructure/airflow/dags/daily_batch_pipeline.py), [infrastructure/airflow/dags/backfill_pipeline.py](infrastructure/airflow/dags/backfill_pipeline.py), [infrastructure/airflow/docker-compose.yaml](infrastructure/airflow/docker-compose.yaml) | Airflow triggers Databricks notebooks; retries configured.                                                       |
| Catalog/SQL access                                      |     ✅ | [docs/architecture.md](docs/architecture.md), [docs/security.md](docs/security.md), [pipelines/utils/spark_utils.py](pipelines/utils/spark_utils.py)                                                                                                                                                       | Glue Catalog is used for Iceberg outside Databricks; UC external location guidance is documented for serverless. |
| Columnar formats + open table format                    |     ✅ | [docs/architecture.md](docs/architecture.md), [pipelines/utils/spark_utils.py](pipelines/utils/spark_utils.py), [schemas/](schemas/)                                                                                                                                                                       | Uses Iceberg (open table format) with Parquet underneath (implicit in Spark/Iceberg).                            |
| Justify table tech choice                               |     ✅ | [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md), [docs/architecture.md](docs/architecture.md)                                                                                                                                                                                                       | Iceberg rationale (ACID, time travel, schema evolution).                                                         |
| Pipelines: raw→staged→curated                           |     ✅ | [pipelines/raw_to_staged/](pipelines/raw_to_staged/), [pipelines/enrichment/](pipelines/enrichment/), [pipelines/curated/](pipelines/curated/)                                                                                                                                                             | Notebook entrypoints are orchestrated by Airflow DAG.                                                            |
| Transformations in PySpark (cleansing/joins/enrichment) |     ✅ | [pipelines/raw_to_staged/](pipelines/raw_to_staged/), [pipelines/enrichment/](pipelines/enrichment/), [pipelines/curated/trends.py](pipelines/curated/trends.py)                                                                                                                                           | Includes dedupe, parsing, joins to manual events, emotion enrichment, aggregations.                              |
| Data Quality checks + fail/alert behavior               |   / 🟡 | [pipelines/data_quality/main.py](pipelines/data_quality/main.py), [pipelines/utils/data_quality.py](pipelines/utils/data_quality.py), [infrastructure/airflow/dags/daily_batch_pipeline.py](infrastructure/airflow/dags/daily_batch_pipeline.py)                                                           | DQ notebook raises if checks fail → Airflow task fails. GE suites are reference only.                            |
| Idempotency                                             |     ✅ | [pipelines/utils/spark_utils.py](pipelines/utils/spark_utils.py)                                                                                                                                                                                                                                           | Uses overwrite-partitions style writes (`overwritePartitions()` / safe overwrite fallback) by execution date.    |
| Retries + basic observability                           |     ✅ | [infrastructure/airflow/dags/daily_batch_pipeline.py](infrastructure/airflow/dags/daily_batch_pipeline.py), [docs/runbook.md](docs/runbook.md), [pipelines/utils/metadata.py](pipelines/utils/metadata.py)                                                                                                 | Airflow retries + timeouts; runbook includes checks; pipeline_runs metadata recorded.                            |
| Reproducibility & clear documentation                   |     ✅ | [PROJECT_GUIDE.md](PROJECT_GUIDE.md), [docs/runbook.md](docs/runbook.md), [run_all.ps1](run_all.ps1)                                                                                                                                                                                                       | Windows-friendly scripts + runbook.                                                                              |
| IaC (optional)                                          |     ✅ | [infrastructure/terraform/](infrastructure/terraform/)                                                                                                                                                                                                                                                     | Terraform configs exist.                                                                                         |

### 2.3 Cloud platform

| Requirement                        | Status | Evidence                                                                                                     | Notes                                                                                                  |
| ---------------------------------- | -----: | ------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------ |
| Default Azure OR alternative cloud |     ✅ | [project Requirements.md](project%20Requirements.md), [infrastructure/terraform/](infrastructure/terraform/) | This project targets **AWS** (explicit). Your rubric says non-Azure end-to-end earns an automatic “A”. |

---

## 3) Where each major feature is implemented

### 3.1 Ingestion

-   Raw event writing (S3 or `local_seed/` fallback): [api/main.py](api/main.py)
-   Admin seeding workflow script: [scripts/seed_demo_data.ps1](scripts/seed_demo_data.ps1)
-   Stack launcher (API + UIs): [run_all.ps1](run_all.ps1)

### 3.2 Processing (Spark / Databricks)

-   Raw → Staged notebooks: [pipelines/raw_to_staged/](pipelines/raw_to_staged/)
-   Enrichment notebooks (topic normalization, emotion classification): [pipelines/enrichment/](pipelines/enrichment/)
-   Curated data products:
    -   Trends: [pipelines/curated/trends.py](pipelines/curated/trends.py)
    -   Emotion daily: [pipelines/curated/emotion.py](pipelines/curated/emotion.py)
    -   Community health: [pipelines/curated/community_health.py](pipelines/curated/community_health.py)
    -   Feed candidates: [pipelines/curated/feed.py](pipelines/curated/feed.py)

### 3.3 Data Quality

-   Runtime validator: [pipelines/utils/data_quality.py](pipelines/utils/data_quality.py)
-   DQ job/notebook (fails pipeline if DQ fails + writes report): [pipelines/data_quality/main.py](pipelines/data_quality/main.py)
-   Reference Great Expectations suites (JSON): [data_quality/expectations/](data_quality/expectations/)

### 3.4 Metadata + Lineage

-   Pipeline run tracking + context manager: [pipelines/utils/metadata.py](pipelines/utils/metadata.py)
-   “Record metadata” job/notebook: [pipelines/metadata/main.py](pipelines/metadata/main.py)
-   Lineage narrative: [docs/data_lineage.md](docs/data_lineage.md)

### 3.5 Orchestration

-   Daily DAG (raw→staged→enrichment→curated→DQ→metadata): [infrastructure/airflow/dags/daily_batch_pipeline.py](infrastructure/airflow/dags/daily_batch_pipeline.py)
-   Backfill DAG (validated range up to 90 days): [infrastructure/airflow/dags/backfill_pipeline.py](infrastructure/airflow/dags/backfill_pipeline.py)
-   Local Airflow via Docker: [infrastructure/airflow/docker-compose.yaml](infrastructure/airflow/docker-compose.yaml)

### 3.6 Serving / Delivery

-   FastAPI service + endpoints (feed, trends, admin pipelines, admin events, admin DQ list): [api/main.py](api/main.py)
-   API documentation: [api/README.md](api/README.md)
-   Admin Dashboard (Next.js pages for analytics/operations): [admin_dashboard/src/app/](admin_dashboard/src/app/)
-   Admin Dashboard API client (auth token, base URL): [admin_dashboard/src/lib/api.ts](admin_dashboard/src/lib/api.ts)
-   User website: [users_ui/src/app/](users_ui/src/app/)

---

## 4) Deliverables checklist (what to submit / what exists)

| Deliverable                                 | Status | Evidence                                                                                                               |
| ------------------------------------------- | -----: | ---------------------------------------------------------------------------------------------------------------------- |
| Cloud infrastructure documentation          |     ✅ | [docs/architecture.md](docs/architecture.md), [infrastructure/terraform/README.md](infrastructure/terraform/README.md) |
| Security basics                             |     ✅ | [docs/security.md](docs/security.md)                                                                                   |
| Storage layout                              |     ✅ | [docs/architecture.md](docs/architecture.md)                                                                           |
| Costs                                       |     ✅ | [docs/costs.md](docs/costs.md)                                                                                         |
| Trade-offs (Iceberg choice, batching, etc.) |     ✅ | [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md), [docs/architecture.md](docs/architecture.md)                   |
| Reproducible runbook + scripts              |     ✅ | [docs/runbook.md](docs/runbook.md), [PROJECT_GUIDE.md](PROJECT_GUIDE.md), [run_all.ps1](run_all.ps1)                   |

---

## 5) Known gaps / risks (and how to close them fast)

### Gap A — “Public dataset” requirement

If the professor strictly requires a **public dataset**, the repo currently emphasizes **synthetic/seeding** (great for demos) rather than an explicit public-data ingestion module.

Recommended quick fix options (pick one):

1. Add a `scripts/ingest_public_dataset.ps1` + a small `pipelines/ingestion/public_dataset_ingest.py` that downloads a public dataset and writes into `raw/` with the same schema.
2. Add one public API source (e.g., Wikipedia pageview API, Google Trends, GDELT, open government data) and land it into `raw/external_api/` daily.

### Gap B — Great Expectations execution

-   Great Expectations expectation suites exist under [data_quality/expectations/](data_quality/expectations/), but the runtime DQ is currently the Spark-based validator.
-   If the rubric requires GE specifically, add a Databricks job step that runs GE validations and fails the run when suites fail.

---

## 6) Minimal “how to demo” (end-to-end)

1. Start local stack:
    - Use the launcher described in [PROJECT_GUIDE.md](PROJECT_GUIDE.md) and [run_all.ps1](run_all.ps1).
2. Seed raw data (writes to S3 if configured, else `local_seed/`):
    - [scripts/seed_demo_data.ps1](scripts/seed_demo_data.ps1)
3. Run orchestration:
    - Airflow DAG: [infrastructure/airflow/dags/daily_batch_pipeline.py](infrastructure/airflow/dags/daily_batch_pipeline.py)
4. Verify outcomes:
    - Admin UI analytics pages in [admin_dashboard/src/app/](admin_dashboard/src/app/)
    - API docs and endpoints: [api/README.md](api/README.md)

---

## 7) Additional repo documentation

-   Full project guide: [PROJECT_GUIDE.md](PROJECT_GUIDE.md)
-   Implementation summary: [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)
-   Pipeline overview: [pipelines/README.md](pipelines/README.md)
