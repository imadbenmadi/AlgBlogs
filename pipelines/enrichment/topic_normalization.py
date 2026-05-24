# Databricks notebook source
# MAGIC %md
# MAGIC # Enrichment Pipeline - Topic Normalization
# MAGIC
# MAGIC Normalizes `topic_id` in enriched posts to ensure downstream curated jobs have a stable, non-null topic.

# COMMAND ----------

from pyspark.sql.functions import col, when, lit, coalesce, element_at
import sys

# Databricks provides `dbutils` in the notebook runtime. Keep a safe fallback for non-Databricks execution.
dbutils = globals().get("dbutils")


def _add_repo_to_syspath():
    candidates = []
    try:
        base = dbutils.widgets.get("notebook_base_path") if dbutils is not None else None
        if base:
            candidates.append(f"/Workspace{base}")
    except Exception:
        pass
    candidates.append("/Workspace/Repos/AlgBlogs")
    for candidate in candidates:
        if candidate and candidate not in sys.path:
            sys.path.append(candidate)


_add_repo_to_syspath()

from pipelines.utils import (
    get_spark_session,
    get_execution_date,
    get_execution_mode,
    read_from_iceberg,
    write_to_iceberg,
    PipelineContext,
)

from schemas.enriched.posts_enriched_schema import posts_enriched_ddl


def _get_widget(name: str, default: str | None = None):
    try:
        if dbutils is not None:
            return dbutils.widgets.get(name)
    except Exception:
        pass
    return default

# COMMAND ----------

execution_date = get_execution_date()
execution_mode = get_execution_mode()

print("=== Topic Normalization ===")
print(f"Execution Date: {execution_date}")
print(f"Mode: {execution_mode}")

spark = get_spark_session("Topic Normalization")

# Ensure target table exists
spark.sql(posts_enriched_ddl)

# COMMAND ----------

run_id = _get_widget("run_id")
dag_id = _get_widget("dag_id")
task_id = _get_widget("task_id")

pipeline_name = "topic_normalization"
if dag_id and task_id:
    pipeline_name = f"{dag_id}.{task_id}"

with PipelineContext(pipeline_name, run_id=run_id) as ctx:
    df_posts = read_from_iceberg(
        spark,
        catalog="algblogs_catalog",
        database="enriched",
        table="posts_enriched",
        date_filter=execution_date,
    )

    input_count = df_posts.count()
    print(f"Loaded {input_count} enriched posts")

    # Normalize topic_id:
    # - keep existing when present
    # - else fall back to first tag
    # - else set to 'unknown'
    df_norm = df_posts.withColumn(
        "topic_id",
        coalesce(
            when((col("topic_id").isNull()) | (col("topic_id") == ""), element_at(col("tags"), 1)).otherwise(col("topic_id")),
            lit("unknown"),
        ),
    )

    output_count = df_norm.count()

    write_to_iceberg(
        df_norm,
        catalog="algblogs_catalog",
        database="enriched",
        table="posts_enriched",
        mode="overwrite",
        partition_by=["date"],
    )

    ctx.set_metrics(input_count, output_count)
    print(f"Wrote {output_count} normalized posts")

# COMMAND ----------

if dbutils is not None:
    dbutils.notebook.exit("Success: Topic normalization completed")
print("Success: Topic normalization completed")
