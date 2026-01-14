# Schemas (Data-Layer )

This folder defines the **source of truth for the lakehouse / data layer**:

-   What columns exist in each table (raw/staged/enriched/curated)
-   Data types (Spark `StructType` when pipelines run in Spark/Databricks)
-   Table DDL snippets (Iceberg on Databricks / Unity Catalog)
-   Shared reference constants (example: Algeria wilaya mapping)

It is intentionally **not** the API contract.


## How schemas are used in this platform

There are two main consumers:

### 1) Pipelines (Spark / Databricks)

Pipelines use schema modules to:

-   Validate/construct DataFrames using `StructType`
-   Create Iceberg tables using DDL strings
-   Apply consistent partitioning and table properties

### 2) API backend (Databricks SQL / fallback)

The API backend should **not** depend on Spark.
To keep the API aligned with storage shape, the API imports **pure-Python** exports from schema modules, typically:

-   Column lists like `POSTS_CLEAN_COLUMNS` to build safe `SELECT col1, col2, ...` statements
-   Shared constants (example: `ALGERIA_WILAYAS`)

This prevents drift and avoids `SELECT *`.

## Folder layout (raw → staged → enriched → curated)

This repository follows a standard lakehouse progression:

### `raw/`

Ingested, minimally processed data.

-   Append-only (or close to it)
-   Closest shape to source systems
-   Typically partitioned by ingestion timestamp or event time

Example modules: `raw/posts_raw_schema.py`, `raw/comments_raw_schema.py`

### `staged/`

Cleaned / standardized datasets.

-   Normalized columns and timestamps
-   Duplicates removed, types corrected
-   Reference mappings applied (example: wilaya name)

Example modules: `staged/posts_clean_schema.py`, `staged/engagement_clean_schema.py`

### `enriched/`

Staged data with extra derived features.

-   Sentiment/emotion scores
-   NLP tags, topic modeling outputs
-   Additional joins that are still “row-level” (not aggregated)

Example modules: `enriched/posts_enriched_schema.py`, `enriched/comments_enriched_schema.py`

### `curated/`

Query-ready tables for analytics and product features.

-   Daily aggregates (KPIs)
-   Trends/anomaly signals
-   Fact tables for dashboards / experimentation analysis

Example modules:

-   Daily health & safety KPIs: `curated/community_health_daily_schema.py`, `curated/moderation_flags_schema.py`
-   Topic signals: `curated/topic_trends_daily_schema.py`, `curated/topic_emotion_daily_schema.py`
-   Analytics marts (facts): `curated/analytics_marts_schema.py`
-   Pipeline metadata: `curated/pipeline_runs_schema.py`

## What a schema module should export

Schema modules are plain Python modules. Depending on the consumer, they may expose:

### Minimum (recommended)

These are the core pieces that help keep the platform consistent:

-   `*_ddl`: a `CREATE TABLE IF NOT EXISTS ...` string for Iceberg
-   `*_partition_spec`: a list of partition keys/specs (when applicable)
-   `*_table_properties`: dict of Iceberg table properties (when applicable)

### For Spark pipelines

-   `*_schema`: Spark `StructType` (DataFrame schema)

### For the API backend (Spark-free)

-   `*_COLUMNS`: list of column names (pure Python) used to build safe `SELECT` statements
-   Any shared constants used by endpoints (example: reference dictionaries)

## API safety rule: keep schema modules importable without Spark

If a schema module is imported by the API, it must remain importable in a non-Spark environment.

Recommended pattern:

-   Wrap `pyspark.sql.types` imports in a `try/except`, and set Spark symbols to `None` when unavailable.
-   Always keep the `*_COLUMNS` list as pure Python so services can rely on it.

Why: the API should be able to import column lists/constants even when Spark is not installed.

## Conventions

-   **Table names**: snake_case and reflect the layer (`raw.posts`, `staged.posts_clean`, `curated.topic_trends_daily`)
-   **Module names**: `<table>_schema.py` (example: `posts_clean_schema.py`)
-   **Spark schema variable**: lower snake case (example: `posts_clean_schema`)
-   **Column list constant**: upper snake case (example: `POSTS_CLEAN_COLUMNS`)
-   Prefer **explicit column selection** (use `*_COLUMNS`) instead of `SELECT *`

## How to add or change a schema

1. Pick the correct layer: `raw/`, `staged/`, `enriched/`, or `curated/`.
2. Create or update `<table>_schema.py`.
3. Update (or add) the following where applicable:
    - `*_COLUMNS` (if the API or SQL readers will access this table)
    - `*_schema` (if Spark pipelines create/validate DataFrames)
    - `*_ddl` + partition spec + table properties
4. Update the pipeline/SQL that writes the table so it matches the schema.
5. If the API exposes fields from this table: ensure the endpoint selects columns from the `*_COLUMNS` list.

## Examples (what “good” looks like)

-   Staged table with Spark-safe imports + API-safe column list: `staged/posts_clean_schema.py`
-   Curated KPI/trend table with explicit columns and DDL: `curated/topic_trends_daily_schema.py`
