# Pipelines

This folder contains the batch/stream-style data pipelines that turn raw app events into curated datasets used by the feed, analytics, moderation tooling, and dashboards.

At a high level, AlgBlogs follows a **medallion** pattern:

-   **Raw**: append-only JSONL events produced by the API (posts, comments, engagement, moderation signals)
-   **Staged**: cleaned/normalized raw data with consistent types and basic validations
-   **Enriched**: staged data + NLP/ML augmentations (topics, emotion, safety)
-   **Curated**: opinionated, query-ready datasets for product surfaces and admin dashboards

## Directory map

-   `raw_to_staged/`

    -   Cleans raw JSONL into staged tables (dedupe, parse timestamps, standardize IDs)
    -   Typical outputs align with `schemas/staged/`

-   `enrichment/`

    -   Adds derived attributes (topic normalization, emotion classification)
    -   Typical outputs align with `schemas/enriched/`

-   `curated/`

    -   Builds end-user/admin facing datasets (feed candidates, topic trends, moderation flags, community health)
    -   Typical outputs align with `schemas/curated/`

-   `utils/`
    -   Shared helpers for Spark jobs, metadata emission, and data quality hooks

## Where the data comes from

The API writes append-only event records (typically JSONL) to an object-store prefix (S3 if configured, otherwise local fallback in `local_seed/`).

These events are designed so that:

-   product UX can be immediate via SQLite “fast state” (votes, saves, locks, bans)
-   pipelines can still compute consistent long-term truth for analytics and ranking

## Data Quality (DQ)

DQ checks live under `data_quality/`:

-   `data_quality/expectations/` contains **reference** Great Expectations suites (JSON) for key datasets
-   DQ runs can emit artifacts to a `dq-reports/` prefix (S3 when configured)

At runtime, the pipeline executes Spark DataFrame checks (see `pipelines/utils/data_quality.py`) and writes a lightweight report artifact; the GE suites are kept as documentation/reference unless you wire them into the runtime.

The Admin Dashboard surfaces the newest artifacts via:

-   `GET /admin/dq/runs` (API lists available report objects)
-   Admin UI page: `/dq` (lists keys and report links)

If you want richer UI (pass/fail per dataset, run times, etc.), the next step is to have the API parse report JSON and populate `DQRunItem.passed`, `DQRunItem.dataset`, and `DQRunItem.run_time`.

## Schemas

Schema definitions are kept in `schemas/` and grouped by layer:

-   `schemas/raw/` – raw event contracts
-   `schemas/staged/` – cleaned tables
-   `schemas/enriched/` – augmented tables
-   `schemas/curated/` – dashboard/feed-ready tables

Pipelines should write outputs that conform to these schema modules.

## Orchestration & Infrastructure

Orchestration lives under `infrastructure/`:

-   `infrastructure/airflow/`

    -   Dockerfile + `docker-compose.yaml` for local Airflow
    -   DAGs under `infrastructure/airflow/dags/` typically trigger the scripts in this folder

-   `infrastructure/databricks/`

    -   Notebooks/jobs JSON and helper scripts for Databricks runs

-   `infrastructure/terraform/`
    -   Cloud infra definitions (buckets, permissions, etc.)

## Running pipelines locally

Common entry points:

-   `pipelines/raw_to_staged/main.py`
-   `pipelines/enrichment/main.py`
-   `pipelines/curated/backfill_all.py`

You can also use the repo helper scripts:

-   `run_all.ps1` / `run_all.sh`
-   `smoke_test.ps1`

Exact commands vary by environment (Spark/Databricks/Airflow), but the general flow is:

1. Seed or generate raw events
2. Run `raw_to_staged`
3. Run `enrichment`
4. Run `curated`
5. Run DQ validation and publish reports
