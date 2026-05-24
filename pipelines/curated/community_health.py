# Databricks notebook source
# MAGIC %md
# MAGIC # Curated Community Health Pipeline
# MAGIC
# MAGIC Computes daily community health KPIs by wilaya (and a national aggregate).

# COMMAND ----------

from pyspark.sql.functions import (
    col,
    lit,
    count as _count,
    sum as _sum,
    avg,
    when,
    greatest,
    variance,
    approx_count_distinct,
    to_json,
    struct,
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
    read_from_iceberg,
    write_to_iceberg,
    PipelineContext,
)

from schemas.curated.community_health_daily_schema import community_health_daily_ddl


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

spark = get_spark_session("Community Health")

# Ensure target table exists
spark.sql(community_health_daily_ddl)

# COMMAND ----------

df_posts = read_from_iceberg(
    spark,
    catalog="algblogs_catalog",
    database="staged",
    table="posts_clean",
    date_filter=execution_date,
)

df_comments = read_from_iceberg(
    spark,
    catalog="algblogs_catalog",
    database="staged",
    table="comments_clean",
    date_filter=execution_date,
)

df_engagement = read_from_iceberg(
    spark,
    catalog="algblogs_catalog",
    database="staged",
    table="engagement_clean",
    date_filter=execution_date,
)

df_flags = read_from_iceberg(
    spark,
    catalog="algblogs_catalog",
    database="curated",
    table="moderation_flags",
    date_filter=execution_date,
)

df_posts_enriched = read_from_iceberg(
    spark,
    catalog="algblogs_catalog",
    database="enriched",
    table="posts_enriched",
    date_filter=execution_date,
).fillna({
    "anger": 0.0,
    "joy": 0.0,
    "fear": 0.0,
    "sadness": 0.0,
    "neutral": 1.0,
})

emotion_strength = greatest(col("anger"), col("joy"), col("fear"), col("sadness"), col("neutral"))

# Per-wilaya counts
posts_counts = df_posts.groupBy("date", "wilaya_id", "wilaya_name").agg(
    _count(lit(1)).cast("int").alias("total_posts"),
)

comments_counts = df_comments.groupBy("date", "wilaya_id", "wilaya_name").agg(
    _count(lit(1)).cast("int").alias("total_comments"),
)

eng_counts = df_engagement.groupBy("date", "wilaya_id", "wilaya_name").agg(
    _count(lit(1)).cast("int").alias("total_engagement_events"),
)

flagged_counts = df_flags.filter(col("decision") != lit("approved")).groupBy(
    "date", "wilaya_id", "wilaya_name"
).agg(
    _count(lit(1)).cast("int").alias("flagged_content_count"),
)

# Emotion-based indicators
emotion_indicators = df_posts_enriched.withColumn("emotion_strength", emotion_strength).groupBy(
    "date", "wilaya_id", "wilaya_name"
).agg(
    avg((col("joy") - col("anger")).abs()).alias("polarization_score"),
    variance("emotion_strength").alias("emotion_variance"),
)

# Active users: union distinct across posts/comments/engagement
users_posts = df_posts.select("date", "wilaya_id", "wilaya_name", "user_id")
users_comments = df_comments.select("date", "wilaya_id", "wilaya_name", "user_id")
users_eng = df_engagement.select("date", "wilaya_id", "wilaya_name", "user_id")

active_users = users_posts.unionByName(users_comments).unionByName(users_eng).groupBy(
    "date", "wilaya_id", "wilaya_name"
).agg(
    approx_count_distinct("user_id").cast("int").alias("active_users"),
)

# Join all metrics
metrics = posts_counts.join(comments_counts, ["date", "wilaya_id", "wilaya_name"], "full") \
    .join(eng_counts, ["date", "wilaya_id", "wilaya_name"], "full") \
    .join(flagged_counts, ["date", "wilaya_id", "wilaya_name"], "left") \
    .join(emotion_indicators, ["date", "wilaya_id", "wilaya_name"], "left") \
    .join(active_users, ["date", "wilaya_id", "wilaya_name"], "left")

metrics = metrics.fillna({
    "total_posts": 0,
    "total_comments": 0,
    "total_engagement_events": 0,
    "flagged_content_count": 0,
    "polarization_score": 0.0,
    "emotion_variance": 0.0,
    "active_users": 0,
})

metrics = metrics.withColumn(
    "avg_engagement_per_post",
    when(col("total_posts") > lit(0), col("total_engagement_events") / col("total_posts")).otherwise(lit(0.0)),
).withColumn(
    "toxicity_rate",
    when(
        (col("total_posts") + col("total_comments")) > lit(0),
        col("flagged_content_count") / (col("total_posts") + col("total_comments")),
    ).otherwise(lit(0.0)),
)

metrics = metrics.withColumn(
    "alerts_json",
    to_json(
        struct(
            (col("toxicity_rate") > lit(0.10)).alias("high_toxicity"),
            (col("polarization_score") > lit(0.50)).alias("high_polarization"),
            (col("active_users") < lit(10)).alias("low_activity"),
        )
    ),
)

# National aggregate
national = metrics.groupBy("date").agg(
    avg("toxicity_rate").alias("toxicity_rate"),
    avg("polarization_score").alias("polarization_score"),
    avg("emotion_variance").alias("emotion_variance"),
    avg("avg_engagement_per_post").alias("avg_engagement_per_post"),
    _sum("active_users").cast("int").alias("active_users"),
    _sum("total_posts").cast("int").alias("total_posts"),
    _sum("total_comments").cast("int").alias("total_comments"),
    _sum("flagged_content_count").cast("int").alias("flagged_content_count"),
).withColumn("wilaya_id", lit(None).cast("int")) \
 .withColumn("wilaya_name", lit(None).cast("string")) \
 .withColumn(
    "alerts_json",
    to_json(
        struct(
            (col("toxicity_rate") > lit(0.10)).alias("high_toxicity"),
            (col("polarization_score") > lit(0.50)).alias("high_polarization"),
            (col("active_users") < lit(100)).alias("low_activity"),
        )
    ),
)

final_df = metrics.select(
    "date",
    "wilaya_id",
    "wilaya_name",
    "toxicity_rate",
    "polarization_score",
    "emotion_variance",
    "avg_engagement_per_post",
    "active_users",
    "total_posts",
    "total_comments",
    "flagged_content_count",
    "alerts_json",
).unionByName(
    national.select(
        "date",
        "wilaya_id",
        "wilaya_name",
        "toxicity_rate",
        "polarization_score",
        "emotion_variance",
        "avg_engagement_per_post",
        "active_users",
        "total_posts",
        "total_comments",
        "flagged_content_count",
        "alerts_json",
    )
)

run_id = _get_widget("run_id")
dag_id = _get_widget("dag_id")
task_id = _get_widget("task_id")

pipeline_name = "curated_community_health"
if dag_id and task_id:
    pipeline_name = f"{dag_id}.{task_id}"

with PipelineContext(pipeline_name, run_id=run_id) as ctx:
    output_count = final_df.count()
    print(f"Writing {output_count} community health rows")

    write_to_iceberg(
        final_df,
        catalog="algblogs_catalog",
        database="curated",
        table="community_health_daily",
        mode="overwrite",
        partition_by=["date"],
    )

    ctx.set_metrics(0, output_count)

# COMMAND ----------

if dbutils is not None:
    dbutils.notebook.exit("Success: Community health generated")
print("Success: Community health generated")
