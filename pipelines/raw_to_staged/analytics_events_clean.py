# Databricks notebook source
# MAGIC %md
# MAGIC # Raw to Staged Pipeline - Analytics Events Cleaning

# COMMAND ----------

from pyspark.sql.functions import (
    col,
    to_date,
    current_timestamp,
    row_number,
    from_json,
    when,
)
from pyspark.sql.window import Window
from pyspark.sql.types import MapType, StringType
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
    write_to_iceberg,
    PipelineContext,
)

from schemas.raw.analytics_events_raw_schema import analytics_events_raw_schema
from schemas.staged.analytics_events_clean_schema import analytics_events_clean_ddl

# COMMAND ----------

execution_date = get_execution_date()
execution_mode = get_execution_mode()

spark = get_spark_session("Analytics Events Raw to Staged")

full_table_name = "`algblogs_catalog`.`staged`.`analytics_events_clean`"

# Ensure target table exists with the expected schema.
spark.sql(analytics_events_clean_ddl)

raw_path = "s3://algblogs-lakehouse-prod/raw/analytics_events/"


def _path_exists(path: str) -> bool:
    if dbutils is None:
        return True
    try:
        dbutils.fs.ls(path)
        return True
    except Exception:
        return False


# COMMAND ----------

try:
    if not _path_exists(raw_path):
        print(f"No raw analytics events found at {raw_path}; continuing with 0 records.")
        df_raw = spark.createDataFrame([], analytics_events_raw_schema)
    else:
        df_raw = spark.read.format("json").schema(analytics_events_raw_schema).load(raw_path)

    if execution_mode == "daily":
        df_raw = df_raw.filter(to_date(col("created_at")) == execution_date)

    raw_count = df_raw.count()
    print(f"Raw analytics events read: {raw_count}")
except Exception as e:
    print(f"Error reading raw analytics events: {e}")
    raise


# COMMAND ----------

def _get_widget(name: str, default: str | None = None):
    try:
        if dbutils is not None:
            return dbutils.widgets.get(name)
    except Exception:
        pass
    return default


run_id = _get_widget("run_id")
dag_id = _get_widget("dag_id")
task_id = _get_widget("task_id")

pipeline_name = "analytics_events_raw_to_staged"
if dag_id and task_id:
    pipeline_name = f"{dag_id}.{task_id}"

with PipelineContext(pipeline_name, run_id=run_id) as ctx:
    # Deduplicate by event id (best-effort). ingestion_timestamp may be null.
    window_spec = Window.partitionBy("id").orderBy(col("ingestion_timestamp").desc_nulls_last())
    df_dedup = df_raw.withColumn("row_num", row_number().over(window_spec)).filter(col("row_num") == 1).drop("row_num")

    df_with_date = df_dedup.withColumn("date", to_date(col("created_at")))

    map_schema = MapType(StringType(), StringType())
    df_final = (
        df_with_date.withColumn(
            "experiment",
            when(col("experiment").isNotNull(), from_json(col("experiment"), map_schema)).otherwise(None),
        )
        .withColumn(
            "properties",
            when(col("properties").isNotNull(), from_json(col("properties"), map_schema)).otherwise(None),
        )
        .withColumn("processing_timestamp", current_timestamp())
        .select(
            col("id"),
            col("event_name"),
            col("user_id"),
            col("session_id"),
            col("surface"),
            col("post_id"),
            col("comment_id"),
            col("topic_id"),
            col("position"),
            col("ranking_reason"),
            col("experiment"),
            col("properties"),
            col("ip"),
            col("user_agent"),
            col("created_at"),
            col("date"),
            col("source"),
            col("processing_timestamp"),
        )
    )

    clean_count = df_final.count()
    ctx.set_metrics(raw_count, clean_count)

    write_to_iceberg(
        df_final,
        catalog="algblogs_catalog",
        database="staged",
        table="analytics_events_clean",
        mode="overwrite",
        partition_by=["date", "event_name"],
    )

    print(f"Wrote staged.analytics_events_clean: {clean_count}")

# COMMAND ----------

if dbutils is not None:
    dbutils.notebook.exit("Success: analytics events cleaned")
print("Success: analytics events cleaned")
