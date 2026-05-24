# Databricks notebook source
# MAGIC %md
# MAGIC # Curated Feed Generation Pipeline
# MAGIC 
# MAGIC Generates personalized feed candidates:
# MAGIC - Segment-based ranking (wilaya + interest)
# MAGIC - Multi-factor scoring (trend, geo, emotion, freshness, safety)

# COMMAND ----------

from pyspark.sql.functions import (
    col, when, lit, concat, coalesce, array, struct, row_number, dense_rank
)
from pyspark.sql.window import Window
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
    candidates.append('/Workspace/Repos/AlgBlogs')
    for candidate in candidates:
        if candidate and candidate not in sys.path:
            sys.path.append(candidate)


_add_repo_to_syspath()

from pipelines.utils import (
    get_spark_session, get_execution_date, read_from_iceberg,
    write_to_iceberg, PipelineContext
)

from schemas.curated.feed_candidates_daily_schema import feed_candidates_daily_ddl


def _get_widget(name: str, default: str | None = None):
    try:
        if dbutils is not None:
            return dbutils.widgets.get(name)
    except Exception:
        pass
    return default

# COMMAND ----------

execution_date = get_execution_date()
print(f"Execution Date: {execution_date}")

spark = get_spark_session("Feed Generation")

# Ensure target table exists
spark.sql(feed_candidates_daily_ddl)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Load Data Sources

# COMMAND ----------

# Load enriched posts
df_posts = read_from_iceberg(
    spark,
    catalog="algblogs_catalog",
    database="enriched",
    table="posts_enriched",
    date_filter=execution_date
)

# Load trends
df_trends = read_from_iceberg(
    spark,
    catalog="algblogs_catalog",
    database="curated",
    table="topic_trends_daily",
    date_filter=execution_date
)

# Load moderation flags
df_moderation = read_from_iceberg(
    spark,
    catalog="algblogs_catalog",
    database="curated",
    table="moderation_flags",
    date_filter=execution_date
)

print(f"Loaded: {df_posts.count()} posts, {df_trends.count()} trends")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Calculate Feed Scores

# COMMAND ----------

from pyspark.sql.functions import unix_timestamp, hour, expr
from datetime import datetime

# Join posts with trends
df_with_trends = df_posts.alias("p").join(
    df_trends.select("topic_id", "wilaya_id", "trend_score").alias("t"),
    (col("p.topic_id") == col("t.topic_id")) & (col("p.wilaya_id") == col("t.wilaya_id")),
    "left"
)

# Join with moderation flags
df_mod_posts = df_moderation.filter(col("content_type") == "post").select(
    col("content_id").alias("post_id"),
    col("decision").alias("moderation_decision"),
)

df_with_moderation = df_with_trends.join(
    df_mod_posts,
    on="post_id",
    how="left",
)

# Exclude blocked content, keep flagged (will be gated/blurred in UI/API)
df_with_moderation = df_with_moderation.filter(
    (col("moderation_decision").isNull()) | (col("moderation_decision") != lit("blocked"))
)

# Calculate component scores
df_scored = df_with_moderation.withColumn(
    "trend_score_norm",
    coalesce(col("trend_score") / 100.0, lit(0.1))
).withColumn(
    "geo_weight",
    lit(1.0)  # Placeholder for geo-based personalization
).withColumn(
    "emotion_balance",
    # Prefer balanced emotion (not too negative)
    1.0 - (col("anger") + col("fear") + col("sadness")) / 3.0
).withColumn(
    "freshness_score",
    # Decay over 24 hours
    expr(f"1.0 / (1.0 + (unix_timestamp('{execution_date} 23:59:59') - unix_timestamp(created_at)) / 86400.0)")
).withColumn(
    "safety_score",
    when(col("moderation_decision") == lit("flagged"), lit(0.2)).otherwise(lit(1.0))
)

# Calculate base score
df_scored = df_scored.withColumn(
    "base_score",
    (
        col("trend_score_norm") * 0.30 +
        col("geo_weight") * 0.20 +
        col("emotion_balance") * 0.15 +
        col("freshness_score") * 0.25 +
        col("safety_score") * 0.10
    ) * 100.0
)

# Add reason codes
df_scored = df_scored.withColumn(
    "reason_codes",
    array(
        when(col("trend_score_norm") > 0.5, lit("trending")).otherwise(lit(None)),
        when(col("freshness_score") > 0.8, lit("fresh")).otherwise(lit(None)),
        when(col("emotion_balance") > 0.7, lit("balanced")).otherwise(lit(None)),
        when(col("moderation_decision") == lit("flagged"), lit("sensitive")).otherwise(lit(None))
    )
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Generate Feed Candidates by Segment

# COMMAND ----------

run_id = _get_widget("run_id")
dag_id = _get_widget("dag_id")
task_id = _get_widget("task_id")

pipeline_name = "curated_feed"
if dag_id and task_id:
    pipeline_name = f"{dag_id}.{task_id}"

with PipelineContext(pipeline_name, run_id=run_id) as ctx:
    
    # Create segment_id (wilaya:interest_cluster)
    # For now, use simple wilaya-based segmentation
    df_segmented = df_scored.withColumn(
        "segment_id",
        concat(col("wilaya_id"), lit(":all"))
    )
    
    # Rank posts within each segment
    window_spec = Window.partitionBy("segment_id").orderBy(col("base_score").desc())
    
    df_ranked = df_segmented.withColumn(
        "rank",
        row_number().over(window_spec)
    ).filter(
        col("rank") <= 100  # Top 100 per segment
    )
    
    # Select final columns
    df_feed = df_ranked.select(
        col("date"),
        col("segment_id"),
        col("post_id"),
        col("base_score"),
        col("trend_score_norm").alias("trend_score"),
        col("geo_weight"),
        col("emotion_balance"),
        col("freshness_score"),
        col("safety_score"),
        col("rank"),
        col("reason_codes")
    )
    
    output_count = df_feed.count()
    print(f"Generated {output_count} feed candidates")
    
    # Write to curated table
    write_to_iceberg(
        df_feed,
        catalog="algblogs_catalog",
        database="curated",
        table="feed_candidates_daily",
        mode="overwrite",
        partition_by=["date"]
    )
    
    ctx.set_metrics(df_posts.count(), output_count)
    print(f"Successfully wrote {output_count} feed candidates")

# COMMAND ----------

if dbutils is not None:
    dbutils.notebook.exit("Success: Feed candidates generated")
print("Success: Feed candidates generated")
