# Databricks notebook source
# MAGIC %md
# MAGIC # Curated Pipeline - Analytics Marts
# MAGIC
# MAGIC Builds query-ready fact tables from `staged.analytics_events_clean`.

# COMMAND ----------

from pyspark.sql.functions import (
    col,
    lit,
    current_timestamp,
)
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

from schemas.curated.analytics_marts_schema import (
    fact_impressions_ddl,
    fact_clicks_ddl,
    fact_dwell_ddl,
    fact_saves_ddl,
    fact_follows_ddl,
    fact_moderation_actions_ddl,
)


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

spark = get_spark_session("Curated Analytics Marts")

# Ensure curated tables exist.
spark.sql(fact_impressions_ddl)
spark.sql(fact_clicks_ddl)
spark.sql(fact_dwell_ddl)
spark.sql(fact_saves_ddl)
spark.sql(fact_follows_ddl)
spark.sql(fact_moderation_actions_ddl)

# Read staged events (daily filter by `date` column).
df_events = read_from_iceberg(
    spark,
    catalog="algblogs_catalog",
    database="staged",
    table="analytics_events_clean",
    date_filter=execution_date if execution_mode == "daily" else None,
)

# COMMAND ----------

run_id = _get_widget("run_id")
dag_id = _get_widget("dag_id")
task_id = _get_widget("task_id")

pipeline_name = "analytics_marts"
if dag_id and task_id:
    pipeline_name = f"{dag_id}.{task_id}"

with PipelineContext(pipeline_name, run_id=run_id) as ctx:
    rows_in = df_events.count()

    impressions = df_events.filter(col("event_name") == lit("feed_item_impression")).select(
        col("id").alias("event_id"),
        "user_id",
        "session_id",
        "post_id",
        "topic_id",
        "surface",
        "position",
        "ranking_reason",
        "created_at",
        "date",
        "experiment",
        "properties",
        current_timestamp().alias("processing_timestamp"),
    )

    clicks = df_events.filter(col("event_name") == lit("feed_item_click")).select(
        col("id").alias("event_id"),
        "user_id",
        "session_id",
        "post_id",
        "topic_id",
        "surface",
        "position",
        "ranking_reason",
        "created_at",
        "date",
        "experiment",
        "properties",
        current_timestamp().alias("processing_timestamp"),
    )

    dwell = df_events.filter(col("event_name") == lit("post_dwell")).select(
        col("id").alias("event_id"),
        "user_id",
        "session_id",
        "post_id",
        "surface",
        "created_at",
        "date",
        col("properties").getItem(lit("duration_ms")).cast("bigint").alias("dwell_ms"),
        col("properties").getItem(lit("max_scroll_depth_pct")).cast("int").alias("max_scroll_depth_pct"),
        "experiment",
        "properties",
        current_timestamp().alias("processing_timestamp"),
    )

    saves = df_events.filter(col("event_name").isin(["post_saved", "post_unsaved"])).select(
        col("id").alias("event_id"),
        "user_id",
        "session_id",
        "post_id",
        "surface",
        "created_at",
        "date",
        col("event_name").alias("action"),
        "experiment",
        "properties",
        current_timestamp().alias("processing_timestamp"),
    )

    follows = df_events.filter(col("event_name").isin(["topic_followed", "topic_unfollowed"])).select(
        col("id").alias("event_id"),
        "user_id",
        "session_id",
        "topic_id",
        "surface",
        "created_at",
        "date",
        col("event_name").alias("action"),
        "experiment",
        "properties",
        current_timestamp().alias("processing_timestamp"),
    )

    moderation = df_events.filter(
        (col("event_name").startswith(lit("mod_"))) | (col("event_name") == lit("automod_match"))
    ).select(
        col("id").alias("event_id"),
        col("event_name"),
        col("properties").getItem(lit("actor_admin_email")).alias("actor_admin_email"),
        col("properties").getItem(lit("target_user_id")).alias("target_user_id"),
        "post_id",
        "created_at",
        "date",
        "properties",
        current_timestamp().alias("processing_timestamp"),
    )

    # Write outputs.
    write_to_iceberg(impressions, catalog="algblogs_catalog", database="curated", table="fact_impressions", mode="overwrite", partition_by=["date"])
    write_to_iceberg(clicks, catalog="algblogs_catalog", database="curated", table="fact_clicks", mode="overwrite", partition_by=["date"])
    write_to_iceberg(dwell, catalog="algblogs_catalog", database="curated", table="fact_dwell", mode="overwrite", partition_by=["date"])
    write_to_iceberg(saves, catalog="algblogs_catalog", database="curated", table="fact_saves", mode="overwrite", partition_by=["date"])
    write_to_iceberg(follows, catalog="algblogs_catalog", database="curated", table="fact_follows", mode="overwrite", partition_by=["date"])
    write_to_iceberg(moderation, catalog="algblogs_catalog", database="curated", table="fact_moderation_actions", mode="overwrite", partition_by=["date"])

    rows_out = (
        impressions.count()
        + clicks.count()
        + dwell.count()
        + saves.count()
        + follows.count()
        + moderation.count()
    )

    ctx.set_metrics(rows_in, rows_out)

    print("Wrote curated analytics marts")

# COMMAND ----------

if dbutils is not None:
    dbutils.notebook.exit("Success: analytics marts")
print("Success: analytics marts")
