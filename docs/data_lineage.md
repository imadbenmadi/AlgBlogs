# AlgBlogs Intelligence Platform - Data Lineage Documentation

## Overview

This document describes the data lineage and transformations across the AlgBlogs Intelligence Platform, tracking data flow from source to consumption.

## Lineage Tracking Approach

We implement lineage tracking through:

1. **Schema evolution tracking** via Iceberg metadata
2. **Pipeline metadata** in dedicated tracking tables
3. **Transformation documentation** in code comments
4. **Column-level lineage** for critical fields

## Data Sources

### Primary Sources

| Source               | Type                                                       | Frequency         | Volume                    | Owner           |
| -------------------- | ---------------------------------------------------------- | ----------------- | ------------------------- | --------------- |
| Application Database | PostgreSQL Export                                          | Hourly            | ~500 posts/hour           | Backend Team    |
| Engagement Events    | JSONL event drops (API writes to S3 raw or local fallback) | Batch / on-demand | ~2K events/hour (example) | Analytics Team  |
| Manual Events        | Admin API                                                  | Ad-hoc            | ~10 events/day            | Operations Team |

### Data Freshness

-   **Raw Layer**: near-immediate when events are written
-   **Staged Layer**: updated on each pipeline run (default schedule in this repo is every 10 minutes)
-   **Curated Layer**: updated on each pipeline run (downstream of staged/enrichment)
-   **API Layer**: Real-time reads from curated layer

## Lineage Diagrams

### Posts Data Lineage

```
┌─────────────────────┐
│ Application DB      │
│ - users table       │
│ - posts table       │
└──────────┬──────────┘
           │ DB Export (Hourly)
           │
┌──────────▼──────────┐
│ S3 Raw Landing      │
│ (JSON files)        │
└──────────┬──────────┘
           │ Ingestion
           │
┌──────────▼──────────┐
│ RAW: posts_raw      │
│ - post_id           │
│ - user_id           │
│ - created_at        │
│ - wilaya_id         │
│ - title             │
│ - body              │
│ - tags              │
└──────────┬──────────┘
           │ Raw → Staged Pipeline
           │ - Schema enforcement
           │ - Deduplication
           │ - Add date column
           │ - Add wilaya_name
           │ - Calculate metrics
           │
┌──────────▼──────────┐
│ STAGED: posts_clean │
│ + date              │ (derived: to_date(created_at))
│ + wilaya_name       │ (lookup: ALGERIA_WILAYAS[wilaya_id])
│ + content_length    │ (derived: length(body))
│ + word_count        │ (derived: size(split(body)))
└──────────┬──────────┘
           │ Enrichment Pipeline
           │ - Emotion classification
           │
┌──────────▼──────────┐
│ ENRICHED: posts_... │
│ + anger             │ (ML: emotion_classifier(body))
│ + joy               │ (ML: emotion_classifier(body))
│ + fear              │ (ML: emotion_classifier(body))
│ + sadness           │ (ML: emotion_classifier(body))
│ + neutral           │ (ML: emotion_classifier(body))
└──────────┬──────────┘
           │
           ├─────────────────┐
           │                 │
┌──────────▼──────────┐  ┌──▼───────────────────┐
│ CURATED: trends     │  │ CURATED: feed        │
│ - topic_id          │  │ - post_id            │
│ - trend_score       │  │ - base_score         │
│ - post_count        │  │ - reason_codes       │
└─────────────────────┘  └──────────────────────┘
```

### Engagement Events Lineage

```
┌─────────────────────┐
│ Engagement Events   │
│ (JSONL drops; Kafka │
│ optional)           │
└──────────┬──────────┘
           │ Land to S3 raw
           │
┌──────────▼──────────┐
│ RAW: engagement_... │
│ - event_id          │
│ - event_type        │
│ - post_id           │
│ - user_id           │
│ - created_at        │
└──────────┬──────────┘
           │ Raw → Staged
           │ - Parse metadata JSON
           │ - Validate event_type
           │
┌──────────▼──────────┐
│ STAGED: engagement  │
│ + metadata (Map)    │ (derived: from_json(metadata_json))
└──────────┬──────────┘
           │
           ├──────────────────┐
           │                  │
┌──────────▼──────────┐  ┌───▼─────────────────┐
│ CURATED: trends     │  │ CURATED: community  │
│ - engagement_count  │  │ - engagement metrics│
└─────────────────────┘  └─────────────────────┘
```

### Manual Events Lineage

```
┌─────────────────────┐
│ Admin Dashboard     │
│ (Manual Input)      │
└──────────┬──────────┘
           │ API POST /admin/events
           │
┌──────────▼──────────┐
│ RAW: manual_events  │
│ - event_id          │
│ - event_type        │
│ - keywords[]        │
│ - wilaya_id         │
└──────────┬──────────┘
           │ Raw → Staged
           │ - Validate status
           │ - Add wilaya_name
           │
┌──────────▼──────────┐
│ STAGED: manual_...  │
│ + wilaya_name       │
└──────────┬──────────┘
           │
┌──────────▼──────────┐
│ CURATED: trends     │
│ - event-based trends│
│ - keyword matching  │
└─────────────────────┘
```

## Column-Level Lineage

### trend_score Calculation

```
Source → Transformation → Destination
----------------------------------------

For EVENT-BASED TRENDS:
posts_clean.post_count → COUNT(*) → temp.post_count
posts_clean.user_id → COUNT(DISTINCT user_id) → temp.unique_users
engagement_clean.event_id → COUNT(*) → temp.engagement_count

Calculation:
trend_score = (post_count * 10 + unique_users * 5) * 1.0

For ORGANIC TRENDS:
topic_trends_daily[-7d].post_count → AVG(post_count) → baseline.avg_post_count
posts_clean.post_count → post_count → current.post_count

Calculation:
post_growth = (current.post_count - baseline.avg_post_count) / baseline.avg_post_count
user_growth = (current.unique_users - baseline.avg_unique_users) / baseline.avg_unique_users
trend_score = (post_growth * 50 + user_growth * 30 + current.post_count * 0.5) * 1.0
```

### base_score (Feed Scoring) Calculation

```
Components:
1. trend_score_norm = trend_score / 100.0 (weight: 0.30)
2. geo_weight = 1.0 (weight: 0.20) [placeholder for personalization]
3. emotion_balance = 1.0 - (anger + fear + sadness) / 3.0 (weight: 0.15)
4. freshness_score = 1.0 / (1.0 + age_in_days) (weight: 0.25)
5. safety_score = 1.0 if approved, 0.0 if flagged (weight: 0.10)

Formula:
base_score = (
    trend_score_norm * 0.30 +
    geo_weight * 0.20 +
    emotion_balance * 0.15 +
    freshness_score * 0.25 +
    safety_score * 0.10
) * 100.0
```

### emotion_balance Calculation

```
Source:
posts_enriched.anger → ML model output [0.0-1.0]
posts_enriched.fear → ML model output [0.0-1.0]
posts_enriched.sadness → ML model output [0.0-1.0]

Calculation:
negative_score = (anger + fear + sadness) / 3.0
emotion_balance = 1.0 - negative_score

Range: [0.0-1.0]
- 1.0 = No negative emotions (balanced)
- 0.0 = High negative emotions (unbalanced)
```

## Transformation Logic

### Deduplication Strategy

```python
# Posts deduplication
window_spec = Window.partitionBy("post_id").orderBy(col("ingestion_timestamp").desc())
df_dedup = df_raw.withColumn("row_num", row_number().over(window_spec)) \
    .filter(col("row_num") == 1) \
    .drop("row_num")
```

**Business Rule**: Keep the latest ingested version of each post_id.

### Date Partition Logic

```python
# All tables partitioned by date for efficient queries
df_with_date = df.withColumn("date", to_date(col("created_at")))

# Partition spec
partition_by = ["date"]  # or ["date", "wilaya_id"] for geo-partitioned tables
```

### Wilaya Enrichment

```python
# Add wilaya name from lookup dictionary
from schemas.staged.posts_clean_schema import ALGERIA_WILAYAS

wilaya_mapping = ALGERIA_WILAYAS  # {1: "Adrar", 2: "Chlef", ...}
df_with_wilaya = df.withColumn(
    "wilaya_name",
    when(col("wilaya_id") == 1, "Adrar")
    .when(col("wilaya_id") == 2, "Chlef")
    # ... (58 wilayas)
)
```

## Impact Analysis

### Downstream Dependencies

#### If `posts_clean` Schema Changes:

**Direct Impact:**

-   `posts_enriched` (enrichment pipeline)
-   `topic_trends_daily` (curated trends pipeline)
-   `feed_candidates_daily` (feed generation pipeline)

**Indirect Impact:**

-   API `/feed` endpoint
-   Admin dashboard analytics

**Mitigation:**

-   Schema evolution via Iceberg
-   Backward compatibility checks
-   Staged rollout

#### If `emotion_classifier` Model Changes:

**Impact:**

-   `posts_enriched.anger/joy/fear/sadness/neutral`
-   `topic_emotion_daily` aggregations
-   `feed_candidates_daily.emotion_balance`

**Mitigation:**

-   A/B test new model
-   Compare distributions
-   Gradual rollout

## Data Retention & Archival

### Retention Policy

| Layer    | Retention | Archive              | Justification            |
| -------- | --------- | -------------------- | ------------------------ |
| Raw      | 2 years   | Glacier after 1 year | Compliance, reprocessing |
| Staged   | 1 year    | Delete after 1 year  | Derived from raw         |
| Curated  | 3 years   | IA after 1 year      | Historical analysis      |
| Metadata | 5 years   | No archival          | Audit trail              |

### Time Travel

```sql
-- Query historical snapshot (Iceberg feature)
SELECT * FROM algblogs_catalog.staged.posts_clean
FOR SYSTEM_TIME AS OF '2024-01-01 00:00:00';

-- Query by snapshot ID
SELECT * FROM algblogs_catalog.staged.posts_clean
FOR SYSTEM_VERSION AS OF 12345678;

-- View snapshots
SELECT * FROM algblogs_catalog.staged.posts_clean.snapshots;
```

## Lineage Query Examples

### Trace a Specific Post

```sql
-- 1. Find in raw
SELECT * FROM algblogs_catalog.raw.posts
WHERE post_id = 'abc123';

-- 2. Find in staged
SELECT * FROM algblogs_catalog.staged.posts_clean
WHERE post_id = 'abc123';

-- 3. Find in enriched
SELECT * FROM algblogs_catalog.enriched.posts_enriched
WHERE post_id = 'abc123';

-- 4. Find in feed
SELECT * FROM algblogs_catalog.curated.feed_candidates_daily
WHERE post_id = 'abc123';
```

### Audit Pipeline Transformations

```sql
-- Pipeline runs for a specific date
SELECT
  pipeline_name,
  start_time,
  end_time,
  rows_in,
  rows_out,
  ROUND((rows_out / rows_in) * 100, 2) as retention_rate
FROM algblogs_catalog.metadata.pipeline_runs
WHERE DATE(start_time) = '2024-01-15'
ORDER BY start_time;
```

### Data Quality Lineage

```sql
-- Track DQ failures over time
SELECT
  DATE(start_time) as date,
  pipeline_name,
  dq_passed,
  dq_report_path
FROM algblogs_catalog.metadata.pipeline_runs
WHERE dq_passed = false
ORDER BY start_time DESC
LIMIT 50;
```

## Metadata Management

### Iceberg Metadata

Iceberg automatically tracks:

-   Schema evolution history
-   Partition evolution
-   Snapshot lineage
-   File-level statistics

Access via:

```sql
-- Schema history
SELECT * FROM algblogs_catalog.staged.posts_clean.history;

-- Current metadata
SELECT * FROM algblogs_catalog.staged.posts_clean.metadata;

-- Files
SELECT * FROM algblogs_catalog.staged.posts_clean.files;
```

### Custom Metadata

Stored in `pipeline_runs` table:

-   Run ID (UUID)
-   Pipeline name
-   Execution timestamps
-   Row counts (input/output)
-   Data quality results
-   Error messages

## Compliance & Auditing

### GDPR Compliance

**Right to be Forgotten:**

```sql
-- Delete user data across all tables
DELETE FROM algblogs_catalog.raw.posts WHERE user_id = 'user123';
DELETE FROM algblogs_catalog.staged.posts_clean WHERE user_id = 'user123';
-- Continue for all tables...
```

**Data Access Audit:**

```sql
-- Track who accessed what data
SELECT * FROM audit_logs
WHERE table_name = 'posts_clean'
  AND user_id = 'user123'
  AND access_time >= '2024-01-01';
```

### Change Tracking

All changes tracked via:

1. Git commits for code changes
2. Iceberg snapshots for data changes
3. Pipeline metadata for transformation changes
4. API audit logs for admin actions

## Tools & Visualization

### Recommended Tools

1. **OpenLineage**: Open-source lineage standard
2. **Apache Atlas**: Metadata management
3. **Marquez**: Lineage visualization
4. **Amundsen**: Data discovery

### Implementation Roadmap

**Phase 1 (Current):**

-   Manual documentation
-   Pipeline metadata tracking
-   Iceberg built-in features

**Phase 2 (Q2 2024):**

-   OpenLineage integration
-   Automated lineage capture
-   Lineage API

**Phase 3 (Q3 2024):**

-   Lineage visualization UI
-   Impact analysis automation
-   Real-time lineage tracking
