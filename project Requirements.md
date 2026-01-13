-   **Cloud**: AWS
-   **Storage**: Amazon **S3** (medallion: raw/staged/curated)
-   **Compute**: **Databricks on AWS** (Spark)
-   **Catalog**: **AWS Glue Data Catalog**
-   **Orchestration**: Airflow (or Databricks Workflows if you choose to simplify)
-   **Table format**: **Apache Iceberg** (open table format)
-   **Data Quality**: Spark-based validation (Great Expectations / Deequ acceptable per rubric; GE suites exist as reference)
-   **Serving**: Internal APIs + Admin Dashboard + User Website
-   **Admin Dashboard**: includes both reporting and **operational control** (ingestion, manual event management, pipeline runs)

This is written as “documentation”, not a CV pitch.

---

# AlgBlogs Intelligence Platform — Technical Documentation

## 1. Purpose and Scope

AlgBlogs Intelligence Platform is a cloud-native data engineering system that powers:

1. **User-facing feeds** (ranked content based on trends, geo relevance, and safety rules)
2. **Administrative operations** (manual event ingestion, pipeline execution, monitoring, moderation and enforcement)
3. **Analytics reporting** (trends, emotion/narrative metrics, community health)

The platform implements the end-to-end lifecycle required for the semester task:

-   **Ingestion** → **Processing** → **Data Quality** → **Lineage/Metadata** → **Delivery as Data Product**

The “Admin Dashboard” is not only a reporting UI; it also acts as the **control plane** to manage manual trend/event definitions, trigger pipeline runs, review data quality outcomes, and monitor job health.

---

## 2. Requirement Mapping (Professor Checklist)

### 2.1 Dataset Requirements

-   Uses **multiple raw sources (≥2)**:

    -   Social content: posts, comments (from app DB export and/or event stream)
    -   Engagement events: views, upvotes, reports (stream or snapshots)
    -   Manual events: football matches, political events, local wilaya events (admin-managed dataset)

-   Defines a clear analytical goal:

    -   Trend detection (event-based + organic)
    -   Geo-aware relevance (wilaya)
    -   Emotion analytics
    -   Content safety detection and enforcement
    -   Community health KPIs

### 2.2 Platform Requirements

-   Storage: **S3** raw → staged → curated (medallion)
-   Compute: **Databricks** Spark batch jobs (plus optional streaming)
-   Orchestration: Airflow (or Databricks Workflows)
-   Catalog/SQL access: Glue Data Catalog + Databricks SQL (and optionally Athena)
-   Formats: Parquet + **Iceberg** (open table format)
-   Pipelines: ingestion to raw + staged + curated
-   Data quality: Spark-based checks with fail/alert (GE suites exist as reference unless wired into runtime)
-   Reliability: idempotency, retries, observability
-   Lineage/metadata: run metadata tables + documented lineage; optional OpenLineage integration

### 2.3 Deliverables Requirements

-   Documentation of resources, layout, security basics, costs
-   Justifications of key trade-offs (table format, partitioning, batch vs stream)
-   Step-by-step runbook (reproducibility)

---

## 3. High-Level Architecture

### 3.1 Logical Components

1. **User Website (AlgBlogs Web)**

    - Displays user feed and post pages
    - Produces user events (views, votes, reports)

2. **Admin Dashboard (Control Plane + Reporting)**

    - Manual event ingestion and management
    - Job execution (trigger pipelines)
    - Monitoring and observability
    - Moderation actions and enforcement review
    - Reporting pages (trends, emotion, community health)

3. **Ingestion Layer**

    - Batch: DB exports and file drops
    - Real-time (optional): Kafka topics for events and new content

4. **Processing Layer**

    - Databricks Spark batch for daily curated datasets
    - Optional streaming for near-real-time safety/trend signals

5. **Data Lakehouse**

    - S3 buckets and medallion directories
    - Iceberg tables registered in Glue Catalog

6. **Quality + Governance**

-   Spark-based checks (Great Expectations/Deequ optional)
-   Run metadata tables
-   Lineage documentation (and optional OpenLineage)

7. **Serving Layer**

    - Query layer: Databricks SQL (and/or Athena)
    - Serving store (optional but recommended): PostgreSQL for low-latency API reads
    - Cache/state store: Redis (sessions)

---

## 4. AWS Resources and Layout

### 4.1 S3 Buckets

-   `algblogs-lakehouse-prod` (or dev/staging/prod variants)
-   `algblogs-artifacts` (optional: logs, DQ reports, job artifacts)

### 4.2 Glue Data Catalog

-   Database: `algblogs_lakehouse`
-   Tables: Iceberg tables (staged + curated), optionally raw external tables

### 4.3 Databricks on AWS

-   Workspace
-   Cluster policies (cost control)
-   Jobs/Workflows (scheduled pipelines)
-   Secrets (API tokens, DB credentials)

### 4.4 Orchestration

Option A (recommended for rubric): Airflow

-   DAG triggers Databricks jobs
-   Stores run logs and status

Option B (acceptable if documented): Databricks Workflows

-   Simpler operationally
-   Still provide step-by-step reproducibility

---

## 5. Data Lakehouse Storage Design (Medallion)

### 5.1 Folder Layout on S3

**RAW** (immutable, append-only):

-   `s3://algblogs-lakehouse-prod/raw/posts/`
-   `s3://algblogs-lakehouse-prod/raw/comments/`
-   `s3://algblogs-lakehouse-prod/raw/engagement_events/`
-   `s3://algblogs-lakehouse-prod/raw/manual_events/`

**STAGED** (cleaned/standardized):

-   `s3://algblogs-lakehouse-prod/staged/posts_clean/`
-   `s3://algblogs-lakehouse-prod/staged/comments_clean/`
-   `s3://algblogs-lakehouse-prod/staged/engagement_clean/`
-   `s3://algblogs-lakehouse-prod/staged/manual_events_clean/`

**CURATED** (data products):

-   `s3://algblogs-lakehouse-prod/curated/trends/`
-   `s3://algblogs-lakehouse-prod/curated/emotion/`
-   `s3://algblogs-lakehouse-prod/curated/feed/`
-   `s3://algblogs-lakehouse-prod/curated/moderation/`
-   `s3://algblogs-lakehouse-prod/curated/community_health/`

### 5.2 Table Format

**Apache Iceberg** for staged and curated tables:

-   Schema evolution (content systems evolve)
-   Partition evolution
-   Time travel and rollback
-   Better governance for “data products”

### 5.3 Partitioning Strategy

General rule: partition on fields frequently used for filtering and incremental loads.

Recommended:

-   Most tables: `date`
-   Geo-focused tables: `date`, `wilaya_id`
-   Event analytics: `date`, `event_type`
-   Moderation flags: `date`, `decision`

---

## 6. Core Data Model (Entities and Schemas)

This section describes canonical schemas; raw may contain additional fields.

### 6.1 Raw Entities

**posts_raw**

-   `post_id` (string)
-   `user_id` (string)
-   `created_at` (timestamp)
-   `wilaya_id` (int)
-   `topic_id` (string) or `tags` (array)
-   `title` (string)
-   `body` (string)
-   `language` (string)
-   `source` (string: app_export/seed/etc.)

**comments_raw**

-   `comment_id`
-   `post_id`
-   `user_id`
-   `created_at`
-   `wilaya_id`
-   `body`
-   `language`

**engagement_events_raw**

-   `event_id`
-   `event_type` (view/upvote/downvote/report/comment/share)
-   `post_id`
-   `user_id`
-   `created_at`
-   `wilaya_id`
-   `metadata` (json)

**manual_events_raw** (admin-controlled dataset)

-   `event_id`
-   `event_type` (football/politics/local)
-   `title`
-   `start_time`, `end_time`
-   `wilaya_id` (nullable for national)
-   `keywords` (array of strings)
-   `priority` (int)
-   `created_by` (admin id)
-   `created_at`

### 6.2 Staged Entities (cleaned and normalized)

-   Standardize timestamps to UTC
-   Standardize wilaya_id to integer and validate range
-   Deduplicate by primary key
-   Normalize language tags

### 6.3 Curated Data Products

**topic_trends_daily**

-   `date`
-   `topic_id`
-   `wilaya_id`
-   `trend_score`
-   `trend_type` (event|organic)
-   `event_id` (nullable)
-   `reasons_json` (explainability: velocity drivers)

**topic_emotion_daily**

-   `date`
-   `topic_id`
-   `wilaya_id`
-   `anger`, `joy`, `fear`, `sadness`, `neutral` (floats)
-   `emotion_volatility` (float)
-   `narrative_shift_flag` (boolean)

**feed_candidates_daily** (segment-based or per-wilaya; avoid per-user materialization)

-   `date`
-   `segment_id` (e.g., wilaya_id + interest cluster)
-   `post_id`
-   `base_score`
-   `reason_codes` (array)

**moderation_flags**

-   `date`
-   `content_type` (post|comment)
-   `content_id`
-   `toxicity_score`
-   `hate_score`
-   `violence_score`
-   `decision` (allow|shadow_hide|hide|ban_suggested)
-   `model_version`
-   `created_at`

**community_health_daily**

-   `date`
-   `wilaya_id`
-   `toxicity_rate`
-   `polarization_score`
-   `emotion_variance`
-   `alerts_json`

**pipeline_runs** (metadata)

-   `run_id`
-   `pipeline_name`
-   `start_time`, `end_time`
-   `status`
-   `rows_in`, `rows_out`
-   `dq_passed` (boolean)
-   `dq_report_path` (s3 URI)

---

## 7. Ingestion Design (Admin-Controlled + Automated)

### 7.1 Ingestion Modes

**A) Automated Content Ingestion**

-   Posts/comments ingested daily from app DB export (CSV/JSON/Parquet) to S3 raw
-   Engagement events ingested as:

    -   daily snapshot files into S3 raw, and/or
    -   streaming events (Kafka) appended to raw

**B) Manual Events / Manual Trend Seeds (Admin Input)**
Admin Dashboard provides:

-   Create/update/delete events (football match, political event, local wilaya event)
-   Upload event file (CSV) or create via UI form
-   Optional: define event keywords and priority

This manual event dataset is treated as a first-class raw source and processed the same way as other sources.

### 7.2 Ingestion Contracts

All ingestion endpoints or file drops must satisfy:

-   Unique identifiers (`post_id`, `event_id`, etc.)
-   Timestamps
-   Wilaya mapping
-   Topic mapping approach (topic_id or tags)

---

## 8. Processing Pipelines (Databricks + Orchestration)

### 8.1 Batch Pipelines (Primary)

Batch is the foundation: reliable, easy to backfill, easy to demo.

#### Pipeline 1: Raw → Staged (Cleaning and Standardization)

**Steps**

1. Read raw datasets from S3
2. Schema enforcement (reject unexpected types or map safely)
3. Deduplication
4. Normalize timestamps, wilaya IDs, languages
5. Write staged Iceberg tables (and register in Glue)

**Outputs**

-   staged_posts_clean
-   staged_comments_clean
-   staged_engagement_clean
-   staged_manual_events_clean

#### Pipeline 2: Enrichment (Emotion + Topic Normalization)

**Steps**

1. Apply emotion classification to posts/comments:

    - store per-content emotion scores (post_emotions / comment_emotions)

2. Normalize topics:

    - from tags/keywords
    - optionally from event keywords

**Outputs**

-   staged_post_emotions
-   staged_comment_emotions
-   staged_topic_mapping

#### Pipeline 3: Curated Trend Intelligence

**Event-based trends**

-   Join posts/topics with manual_events by:

    -   time window overlap
    -   keyword match on title/body/tags
    -   same wilaya or national event

-   Produce event-tagged trend contributions

**Organic trends**

-   Compute rolling daily metrics per topic/wilaya:

    -   post count
    -   unique users
    -   engagement counts

-   Trend score based on growth rate vs baseline

**Output**

-   topic_trends_daily

#### Pipeline 4: Curated Emotion & Narrative Intelligence

-   Aggregate emotion distributions per topic/wilaya/day
-   Compute volatility and shift:

    -   volatility: day-to-day change magnitude
    -   shift: change in dominant emotion beyond threshold

**Output**

-   topic_emotion_daily

#### Pipeline 5: Curated Feed Candidate Generation (Non-OLTP)

Goal: produce a ranked candidate set per segment, not per user.

-   Segment definition:

    -   by wilaya + interest cluster (topic categories)

-   Score posts using:

    -   trend_score, geo_weight, emotion_balance, freshness, saturation

**Output**

-   feed_candidates_daily

#### Pipeline 6: Community Health KPIs

Compute admin-level indicators:

-   toxicity rate (from moderation signals)
-   emotion variance / polarization proxies
-   alert generation based on thresholds

**Output**

-   community_health_daily

---

### 8.2 Streaming Pipelines (Optional but aligned with your “real-time feed + moderation”)

If implemented, keep it limited to high-impact tasks:

#### Stream A: Real-time Content Safety

-   Input: new posts/comments/reports
-   Output: moderation_flags (near real-time)
-   Action: user site hides/limits visibility immediately

#### Stream B: Real-time Trend Signals

-   Input: engagement events
-   Rolling windows (e.g., 5min/1h)
-   Output: trend_signals_realtime (used to boost feed temporarily)

Streaming does not replace batch; it augments it. Batch remains the source of truth.

---

## 9. Data Quality (Spark validator; GE/Deequ optional)

### 9.1 Quality Gates

Quality checks run at two levels:

1. **Staged checks**: validate ingestion correctness
2. **Curated checks**: validate data product integrity

### 9.2 Example Checks

**staged_posts_clean**

-   `post_id` not null
-   `created_at` not null
-   `wilaya_id` in allowed range (1..58, or your defined set)
-   duplicate rate < threshold

**staged_engagement_clean**

-   event_type in allowed enum
-   event timestamps valid
-   post_id exists (referential integrity check: optional, but valuable)

**topic_trends_daily**

-   trend_score within expected numeric range
-   completeness: for active day, at least X topics per wilaya

**pipeline failure behavior**

-   If checks fail, orchestration marks run failed
-   DQ report is stored to S3 and visible in Admin Dashboard

---

## 10. Lineage, Metadata, and Observability

### 10.1 Run Metadata

Every pipeline run writes:

-   run_id, status, duration
-   input/output row counts
-   DQ result link (S3 URI)
-   code version (git commit hash if possible)

### 10.2 Lineage Documentation

Minimum requirement:

-   Document lineage in repo docs:

    -   raw posts/comments/events → staged cleaned → curated trends/emotion/feed → dashboard+API
        Optional enhancement:

-   OpenLineage instrumentation for Airflow/Databricks (if time allows)

### 10.3 Logging and Monitoring

-   Databricks job logs
-   Orchestrator logs
-   Alerts on failures (email/Slack optional)

---

## 11. Delivery Layer (User Website + Admin Dashboard)

### 11.1 Admin Dashboard Responsibilities (Control Plane + Reporting)

**Operational Control**

-   Trigger pipeline runs:

    -   “Run daily batch”
    -   “Backfill last 7 days”

-   View pipeline status (from pipeline_runs)
-   View DQ failures and reports
-   Manage manual events:

    -   Create football match events
    -   Define wilaya scope (local/national)
    -   Add keywords and time windows

**Reporting Pages**

-   Trends (event vs organic)
-   Emotion distribution over time
-   Narrative shift alerts
-   Community health KPIs
-   Moderation queue & enforcement history

### 11.2 User Website Responsibilities

-   Read ranked content feed via API
-   Show post detail and comments
-   Submit engagement events (views, upvotes, reports)
-   Enforce moderation decisions (hide flagged content)

---

## 12. Serving and API Strategy

### 12.1 Query Options

-   Databricks SQL endpoints querying Iceberg tables (fast, integrated)
-   Optionally Athena for read-only SQL verification (if configured)

### 12.2 Serving Store (Recommended)

To avoid high latency on direct lake queries for user feed:

-   Materialize latest feed candidates + trend summaries to a serving DB (PostgreSQL)
-   Refresh on each batch run (and incremental updates if streaming is used)

### 12.3 API Endpoints (Conceptual)

-   `GET /feed?user_id=...` (uses session + candidates)
-   `GET /trends?wilaya_id=...`
-   `GET /admin/pipelines/runs`
-   `POST /admin/pipelines/run`
-   `POST /admin/events` (manual event ingestion)
-   `GET /admin/moderation/queue`

---

## 13. Idempotency, Backfills, and Reproducibility

### 13.1 Idempotency

-   Partitioned writes by `date` (and wilaya where needed)
-   Each run overwrites only the partitions for its execution window
-   Deterministic transformation logic (same inputs → same outputs)

### 13.2 Backfills

Admin triggers backfills from dashboard:

-   “Backfill last N days”
-   This reruns pipelines for those partitions and updates curated tables

### 13.3 Reproducibility Runbook

Documentation must include:

-   How to configure S3 paths
-   How to set up Glue catalog
-   How to deploy Databricks notebooks/jobs
-   How to run Airflow DAGs (or Databricks workflows)
-   How to run DQ suite
-   Example commands/scripts

---

## 14. Security Basics

-   IAM roles for Databricks cluster access to S3
-   Principle of least privilege:

    -   separate read/write roles for ingestion vs serving

-   Secrets in Databricks Secret Scope:

    -   DB credentials
    -   Kafka credentials (if used)

-   PII handling:

    -   Avoid storing sensitive user identifiers in curated outputs where not required
    -   Hash user_id in analytics tables if needed

---

## 15. Cost Control

-   Use small Databricks job clusters with auto-termination
-   Batch schedule once daily; backfills only on demand
-   Store Parquet/Iceberg; partition properly to reduce read cost
-   Avoid continuous streaming unless required; if streaming used, keep minimal scope

---

# 16. Implementation Plan (Suggested Order)

1. S3 + Glue setup; define medallion paths
2. Raw ingestion for posts/comments/events into S3
3. Databricks batch pipeline: raw → staged → curated trends
4. Add DQ validation (Spark checks; optional GE/Deequ) + pipeline_runs metadata
5. Admin Dashboard: manual events CRUD + pipeline trigger + pipeline run view
6. User Website: feed rendering via API reading curated/serving tables
7. Add emotion pipeline + dashboard views
8. Add moderation pipeline (batch first, streaming optional)
9. Optional streaming augmentation for real-time feed boosts and rapid moderation

---

## 17. What the Documentation Must Contain (Submission Checklist)

-   Architecture diagram and narrative
-   Data sources description (schema, volume, update cadence, ethics notes)
-   Storage layout (raw/staged/curated)
-   Why Iceberg + partitioning choices
-   Orchestration design and runbook
-   Data quality rules and failure behavior
-   Lineage + metadata approach
-   Observability approach (logs, metrics, pipeline_runs)
-   How dashboard and user website consume data products
-   Costs and operational trade-offs
