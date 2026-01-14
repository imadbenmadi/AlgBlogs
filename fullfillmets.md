
### Platform (infrastructure)
- **Storage (medallion: raw → staged → curated):**   (S3 layout + Iceberg tables per layer).
- **Compute (batch runtime):**   (Databricks/Spark jobs/notebooks for batch processing).
- **Orchestration (scheduler):**   (Airflow DAG runs the full chain with task dependencies + retries).
- **Catalog/SQL access:**   (Glue/Iceberg catalog + Databricks SQL query path for serving).
- **Data formats & open table format:**   (**Parquet** as the columnar storage + **Apache Iceberg** as the open table format).  
  - **Justification:** Iceberg gives ACID-ish table semantics on object storage, schema/partition evolution, snapshot/time travel, and works across engines (not vendor-locked).

### Pipelines (end-to-end)
- **Batch ingestion raw → staged → curated:**  .
- **PySpark transformations (cleanse/join/enrich):**   (cleaning, dedupe, normalization; enrichment; curated products).
- **Curated “data products”:**   (trends, emotion analytics, feed candidates, moderation flags, community health aggregates).

### Data Quality, reliability, observability
- **Data Quality checks:**   as **Spark-based validation** with pass/fail gating + DQ report artifacts.  
  - Great Expectations suites exist as **reference artifacts** (not the primary runtime engine).
- **Idempotency:**   via **partitioned writes** (reruns overwrite only the execution partitions).
- **Retries:**   at orchestration level (Airflow task retries).
- **Observability:**   (structured logs + run metadata like rows in/out + status; API exposes health/metrics endpoints).

### Provisioning approach
- **IaC (Terraform):**  Present (single apply style).
- **Non-IaC option:**  Present (runbook + helper scripts to recreate/demo).

---

## Optional items
- **Streaming/CDC (Kafka/Event Hubs):** 🟡 Not required; described as optional. Current system is **batch-first** (streaming can be added later as an augment, not a replacement).

---

## Known gaps / risks (say this only if asked)
- **Public dataset ingestion:** 🟡 The demo uses **synthetic/seeded data** as the primary source. If the professor requires a public dataset, that’s the main gap.
- **AI moderation:** 🟡 Moderation pipeline exists but uses a **heuristic placeholder** (not a trained model).
- **Community health UI/API exposure:** 🟡 Pipeline exists; viewing it may be limited depending on which UI pages/endpoints you demo.

---

## 90-second defense (trade-offs)
- **Why batch-first:** simplest to make correct, supports backfills, deterministic, cheaper to operate; streaming is optional for “freshness boosts.”
- **Why Iceberg:** open standard, time travel/snapshots, schema evolution, better governance on S3; avoids locking into a single vendor table format.
- **How reliability is achieved:** partition overwrite idempotency + Airflow retries + DQ gating + pipeline run metadata.

---

## Fast demo flow (end-to-end)
1. **Start API + Admin + User UI** (launcher script).
2. **Seed data from Admin** (generates fresh random users/posts/comments/events).
3. **Trigger the batch pipeline** (Airflow or Admin “run pipeline” control).
4. **Show outputs**: trends, feed preview, moderation flags, and DQ results/run history.