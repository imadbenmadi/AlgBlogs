# AlgBlogs Intelligence Platform - Operational Runbook

## Table of Contents

1. [Daily Operations](#daily-operations)
2. [Pipeline Execution](#pipeline-execution)
3. [Monitoring](#monitoring)
4. [Troubleshooting](#troubleshooting)
5. [Maintenance](#maintenance)

---

## Daily Operations

### Morning Checklist (8:00 AM)

1. **Check Pipeline Status**

    ```bash
    # View Airflow DAG status
    airflow dags list-runs -d algblogs_daily_batch_pipeline

    # Check latest run
    airflow dags state algblogs_daily_batch_pipeline $(date +%Y-%m-%d)
    ```

2. **Verify Data Quality**

    ```sql
    -- Check DQ results
    SELECT * FROM algblogs_catalog.metadata.pipeline_runs
    WHERE DATE(start_time) = CURRENT_DATE
    ORDER BY start_time DESC;
    ```

3. **Monitor API Health**

    ```bash
    curl http://api.algblogs.com/
    # Expected: {"service": "AlgBlogs Intelligence API", "status": "healthy"}
    ```

4. **Review Moderation Queue**
    ```bash
    curl "http://api.algblogs.com/admin/moderation/queue?limit=10"
    ```

---

## Pipeline Execution

### Running Daily Pipeline

**Automatic Execution:**

-   Scheduled by Airflow (default in this repo: every 10 minutes, `*/10 * * * *`)
-   Triggered by Airflow scheduler
-   Processes data for the current `execution_date` (configurable)

**Manual Trigger:**

```bash
# Trigger via Airflow CLI
airflow dags trigger algblogs_daily_batch_pipeline

# Trigger via API
curl -X POST "http://api.algblogs.com/admin/pipelines/run?pipeline_name=daily_batch_pipeline"
```

### Backfill Historical Data

**Use Case:** Reprocess data for a specific date range

```bash
# Via Airflow CLI
airflow dags trigger algblogs_backfill_pipeline \
  -c '{"start_date": "2024-01-01", "end_date": "2024-01-07"}'

# Via API
curl -X POST "http://api.algblogs.com/admin/pipelines/run" \
  -H "Content-Type: application/json" \
  -d '{
    "pipeline_name": "backfill_pipeline",
    "start_date": "2024-01-01",
    "end_date": "2024-01-07"
  }'
```

**Constraints:**

-   Maximum range: 90 days
-   Run during off-peak hours
-   Monitor cluster resources

### Pipeline Stages

#### 1. Raw to Staged (30 min)

```bash
# Monitor progress
airflow tasks state algblogs_daily_batch_pipeline raw_to_staged 2024-01-15

# View logs
airflow tasks logs algblogs_daily_batch_pipeline raw_to_staged 2024-01-15
```

**Success Criteria:**

-   All raw tables processed
-   Deduplication applied
-   Wilaya names added
-   Row count within expected range

#### 2. Enrichment (45 min)

```bash
# Check emotion classification
SELECT COUNT(*), AVG(anger), AVG(joy), AVG(neutral)
FROM algblogs_catalog.enriched.posts_enriched
WHERE date = '2024-01-15';
```

**Success Criteria:**

-   Emotion scores between 0-1
-   No null emotion values
-   Processing time < 60 min

#### 3. Curated Products (30 min)

```bash
# Verify trends generated
SELECT trend_type, COUNT(*) as count
FROM algblogs_catalog.curated.topic_trends_daily
WHERE date = '2024-01-15'
GROUP BY trend_type;
```

**Success Criteria:**

-   Both event and organic trends present
-   Trend scores > 0
-   All wilayasrepresented

#### 4. Feed Generation (15 min)

```bash
# Check feed candidates
SELECT segment_id, COUNT(*) as candidates
FROM algblogs_catalog.curated.feed_candidates_daily
WHERE date = '2024-01-15'
GROUP BY segment_id;
```

**Success Criteria:**

-   All segments have candidates
-   Ranks are sequential
-   Scores are normalized

---

## Monitoring

### Key Metrics

#### Pipeline Health

```sql
-- Success rate (last 7 days)
SELECT
  DATE(start_time) as date,
  COUNT(*) as total_runs,
  SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as successful,
  AVG(UNIX_TIMESTAMP(end_time) - UNIX_TIMESTAMP(start_time)) as avg_duration_sec
FROM algblogs_catalog.metadata.pipeline_runs
WHERE start_time >= DATE_SUB(CURRENT_DATE, 7)
GROUP BY DATE(start_time)
ORDER BY date DESC;
```

#### Data Quality

```sql
-- DQ pass rate
SELECT
  DATE(start_time) as date,
  AVG(CASE WHEN dq_passed THEN 1.0 ELSE 0.0 END) as dq_pass_rate
FROM algblogs_catalog.metadata.pipeline_runs
WHERE start_time >= DATE_SUB(CURRENT_DATE, 7)
GROUP BY DATE(start_time);
```

#### Data Volume

```sql
-- Daily data volume
SELECT
  date,
  COUNT(*) as post_count,
  COUNT(DISTINCT user_id) as unique_users
FROM algblogs_catalog.staged.posts_clean
WHERE date >= DATE_SUB(CURRENT_DATE, 7)
GROUP BY date
ORDER BY date DESC;
```

### Alerts

**Critical:**

-   Pipeline failure
-   DQ check failure > 3 consecutive runs
-   API downtime > 5 min
-   Zero data ingested

**Warning:**

-   Pipeline duration > 2 hours
-   DQ check failure (single occurrence)
-   API latency > 500ms
-   Low data volume (< 50% of avg)

### Dashboards

**Airflow UI:**

-   URL: http://airflow.algblogs.internal:8080
-   Monitor DAG runs, task status, logs

**Databricks Jobs:**

-   URL: https://<workspace>.databricks.com/jobs
-   View cluster metrics, notebook outputs

**CloudWatch:**

-   Metrics: S3 bucket metrics, API latency
-   Logs: Application logs, error tracking

---

## Troubleshooting

### Common Issues

#### 0. Unity Catalog S3 Access Error (Serverless)

**Symptoms:**

-   Databricks job fails early with an error like:
    -   `[NO_PARENT_EXTERNAL_LOCATION_FOR_PATH] No parent external location was found for path 's3://algblogs-lakehouse-prod/...'`

**Cause:**

-   Serverless compute enforces Unity Catalog credential scopes. Any direct S3 path access (table `LOCATION 's3://...'` or `spark.read.parquet('s3://...')`) must be covered by a Unity Catalog **External Location**.

**Resolution:**

1. Have a UC metastore admin create a Storage Credential + External Location for the bucket.
2. Grant `READ FILES`, `WRITE FILES`, and `CREATE EXTERNAL TABLE` on that external location to the principal running the jobs.

Use the ready-to-run template in [infrastructure/databricks/uc_external_location_setup.sql](../infrastructure/databricks/uc_external_location_setup.sql).

#### 1. Pipeline Failure

**Symptoms:**

-   Task marked as failed in Airflow
-   Email alert received

**Diagnosis:**

```bash
# View task logs
airflow tasks logs algblogs_daily_batch_pipeline <task_id> 2024-01-15

# Check Databricks job
# Navigate to Databricks Jobs UI and view failed job
```

**Resolution:**

1. Identify error from logs
2. Fix data issue or code bug
3. Retry failed task:
    ```bash
    airflow tasks clear algblogs_daily_batch_pipeline -t <task_id> -s 2024-01-15 -e 2024-01-15
    ```

#### 2. Data Quality Failure

**Symptoms:**

-   `dq_passed = false` in pipeline_runs
-   DQ report in S3

**Diagnosis:**

```bash
# Download DQ report
aws s3 cp s3://algblogs-lakehouse-prod/dq-reports/posts_clean/2024-01-15/ ./dq-report/ --recursive

# View report
cat dq-report/part-00000
```

**Resolution:**

1. Review specific validation failures
2. Check for data anomalies
3. If expected (e.g., holiday), document and proceed
4. If unexpected, investigate root cause

#### 3. Missing Data

**Symptoms:**

-   Zero or very low row count
-   User reports missing content

**Diagnosis:**

```sql
-- Check raw data
SELECT COUNT(*) FROM algblogs_catalog.raw.posts
WHERE DATE(ingestion_timestamp) = '2024-01-15';

-- Check staged data
SELECT COUNT(*) FROM algblogs_catalog.staged.posts_clean
WHERE date = '2024-01-15';
```

**Resolution:**

1. If raw data missing: Check ingestion process
2. If staging failed: Check deduplication logic
3. Re-run pipeline after fix

#### 4. High Latency

**Symptoms:**

-   API response time > 500ms
-   User complaints about slow feed

**Diagnosis:**

```bash
# Check API health
curl -w "@curl-format.txt" -o /dev/null -s http://api.algblogs.com/feed?user_id=test

# Check Spark query performance
# Review Databricks query plans
```

**Resolution:**

1. Check if data partitions are optimized
2. Run Iceberg compaction:
    ```sql
    CALL algblogs_catalog.system.rewrite_data_files('curated.feed_candidates_daily');
    ```
3. Add caching layer (Redis)

#### 5. Emotion Classification Errors

**Symptoms:**

-   All emotion scores are neutral
-   Processing time significantly increased

**Diagnosis:**

```python
# Test emotion model
from transformers import pipeline
classifier = pipeline("text-classification",
                     model="j-hartmann/emotion-english-distilroberta-base")
result = classifier("I am very happy today!")
print(result)
```

**Resolution:**

1. Check model cache: `/dbfs/mnt/models/emotion_classifier`
2. Re-download model if corrupted
3. Increase cluster timeout settings

---

## Maintenance

### Weekly Tasks

**Sunday 10:00 PM:**

1. **Iceberg Table Optimization**

    ```sql
    -- Compact small files
    CALL algblogs_catalog.system.rewrite_data_files('staged.posts_clean');
    CALL algblogs_catalog.system.rewrite_data_files('curated.feed_candidates_daily');

    -- Remove old snapshots (keep 7 days)
    CALL algblogs_catalog.system.expire_snapshots('staged.posts_clean',
         TIMESTAMP '2024-01-08 00:00:00');
    ```

2. **Data Retention**

    ```sql
    -- Archive old raw data (already handled by S3 lifecycle)
    -- Delete old DQ reports
    aws s3 rm s3://algblogs-lakehouse-prod/dq-reports/ \
      --recursive --exclude "*" --include "$(date -d '30 days ago' +%Y-%m-%d)*"
    ```

3. **Performance Review**
    - Review slowest queries
    - Optimize partition strategy
    - Update cluster configurations

### Monthly Tasks

**1st of Month:**

1. **Cost Review**

    - Analyze AWS cost explorer
    - Review Databricks DBU usage
    - Optimize resource allocation

2. **Capacity Planning**

    - Review data growth trends
    - Forecast storage needs
    - Plan cluster scaling

3. **Security Audit**
    - Review IAM permissions
    - Rotate API keys
    - Check access logs

### Quarterly Tasks

1. **Disaster Recovery Test**

    - Test backup restoration
    - Verify time travel capability
    - Run failover procedures

2. **Performance Benchmarking**

    - Measure end-to-end latency
    - Compare against SLAs
    - Document improvements

3. **Documentation Update**
    - Review and update runbooks
    - Document new features
    - Update architecture diagrams

---

## Emergency Procedures

### Complete System Outage

1. **Assess Impact**

    - Check all components (S3, Databricks, Airflow, API)
    - Identify root cause

2. **Notify Stakeholders**

    - Send incident notification
    - Update status page

3. **Recovery Steps**

    ```bash
    # 1. Check S3 access
    aws s3 ls s3://algblogs-lakehouse-prod/

    # 2. Restart Airflow
    systemctl restart airflow-webserver
    systemctl restart airflow-scheduler

    # 3. Restart API
    kubectl rollout restart deployment/algblogs-api

    # 4. Trigger pipeline
    airflow dags trigger algblogs_daily_batch_pipeline
    ```

4. **Post-Incident**
    - Document root cause
    - Implement preventive measures
    - Conduct retrospective

---

## Contact Information

**On-Call Schedule:**

-   Primary: data-engineering-primary@algblogs.com
-   Secondary: data-engineering-secondary@algblogs.com
-   Escalation: engineering-manager@algblogs.com

**Support Channels:**

-   Slack: #data-engineering
-   PagerDuty: AlgBlogs Data Platform
-   Email: data-platform@algblogs.com
