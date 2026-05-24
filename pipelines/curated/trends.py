# Databricks notebook source
# MAGIC %md
# MAGIC # Curated Trend Intelligence Pipeline
# MAGIC 
# MAGIC Generates trend intelligence combining:
# MAGIC - Event-based trends (linked to manual events)
# MAGIC - Organic trends (emerging from user activity)

# COMMAND ----------

from pyspark.sql.functions import (
    col, count, countDistinct, sum as _sum, avg, when, lit,
    to_date, datediff, current_date, expr, array, struct, to_json, explode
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

from schemas.curated.topic_trends_daily_schema import topic_trends_daily_ddl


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

spark = get_spark_session("Trend Intelligence")

# Ensure target table exists
spark.sql(topic_trends_daily_ddl)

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

# Load engagement events
df_engagement = read_from_iceberg(
    spark,
    catalog="algblogs_catalog",
    database="staged",
    table="engagement_clean",
    date_filter=execution_date
)

# Load manual events (active events)
df_manual_events = spark.table("algblogs_catalog.staged.manual_events_clean") \
    .filter(col("status") == "active") \
    .filter(col("start_time") <= execution_date) \
    .filter((col("end_time").isNull()) | (col("end_time") >= execution_date))

print(f"Loaded data: {df_posts.count()} posts, {df_engagement.count()} events, {df_manual_events.count()} manual events")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Calculate Event-Based Trends

# COMMAND ----------

# Join posts with manual events based on keywords and wilaya
from pyspark.sql.functions import lower

# Create exploded keywords for matching
df_events_expanded = df_manual_events.select(
    col("event_id"),
    col("event_type"),
    col("wilaya_id").alias("event_wilaya_id"),
    explode(col("keywords")).alias("keyword")
)

# Match posts to events
df_posts_matched = df_posts.alias("p").join(
    df_events_expanded.alias("e"),
    (
        (lower(col("p.title")).contains(lower(col("e.keyword")))) |
        (lower(col("p.body")).contains(lower(col("e.keyword"))))
    ) &
    (
        (col("e.event_wilaya_id").isNull()) |  # National event
        (col("p.wilaya_id") == col("e.event_wilaya_id"))  # Wilaya match
    ),
    "left"
)

# Aggregate event-based trends
df_event_posts = df_posts_matched \
    .filter(col("event_id").isNotNull()) \
    .select("date", "topic_id", "wilaya_id", "wilaya_name", "event_id", "post_id", "user_id")

df_event_trends = df_event_posts \
    .groupBy("date", "topic_id", "wilaya_id", "wilaya_name", "event_id") \
    .agg(
        countDistinct("post_id").alias("post_count"),
        countDistinct("user_id").alias("unique_users"),
        lit("event").alias("trend_type")
    )

# Calculate trend score (normalized by wilaya population and recency)
df_event_trends = df_event_trends.withColumn(
    "trend_score",
    (col("post_count") * 10 + col("unique_users") * 5) * 1.0
)

# Add engagement counts (sum engagement events for posts mapped to an event trend)
df_eng_counts = df_engagement.groupBy("post_id").agg(count("*").alias("eng_count"))

df_event_eng = df_event_posts.select(
    "date", "topic_id", "wilaya_id", "event_id", "post_id"
).join(
    df_eng_counts,
    "post_id",
    "left"
).groupBy(
    "date", "topic_id", "wilaya_id", "event_id"
).agg(
    _sum(when(col("eng_count").isNotNull(), col("eng_count")).otherwise(0)).cast("int").alias("engagement_count")
)

df_event_trends_with_eng = df_event_trends.join(
    df_event_eng,
    on=["date", "topic_id", "wilaya_id", "event_id"],
    how="left"
).withColumn(
    "engagement_count",
    when(col("engagement_count").isNotNull(), col("engagement_count")).otherwise(lit(0))
)

print(f"Event-based trends: {df_event_trends.count()}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Calculate Organic Trends

# COMMAND ----------

# Aggregate post activity by topic and wilaya
df_topic_activity = df_posts \
    .groupBy("date", "topic_id", "wilaya_id", "wilaya_name") \
    .agg(
        count("post_id").alias("post_count"),
        countDistinct("user_id").alias("unique_users")
    )

# Get historical baseline (last 7 days)
from datetime import datetime, timedelta
baseline_start = (datetime.strptime(execution_date, "%Y-%m-%d") - timedelta(days=7)).strftime("%Y-%m-%d")

df_historical = spark.table("algblogs_catalog.curated.topic_trends_daily") \
    .filter((col("date") >= baseline_start) & (col("date") < execution_date)) \
    .groupBy("topic_id", "wilaya_id") \
    .agg(
        avg("post_count").alias("avg_post_count"),
        avg("unique_users").alias("avg_unique_users")
    )

# Calculate trend score based on deviation from baseline
df_organic_trends = df_topic_activity.alias("a").join(
    df_historical.alias("h"),
    (col("a.topic_id") == col("h.topic_id")) & (col("a.wilaya_id") == col("h.wilaya_id")),
    "left"
).withColumn(
    "post_growth",
    when(
        col("avg_post_count").isNotNull(),
        (col("post_count") - col("avg_post_count")) / col("avg_post_count")
    ).otherwise(1.0)
).withColumn(
    "user_growth",
    when(
        col("avg_unique_users").isNotNull(),
        (col("unique_users") - col("avg_unique_users")) / col("avg_unique_users")
    ).otherwise(1.0)
).withColumn(
    "trend_score",
    ((col("post_growth") * 50) + (col("user_growth") * 30) + (col("post_count") * 0.5)) * 1.0
).filter(
    col("trend_score") > 5.0  # Only significant trends
)

df_topic_engagement = df_posts.select("date", "topic_id", "wilaya_id", "post_id").join(
    df_eng_counts,
    "post_id",
    "left"
).groupBy("date", "topic_id", "wilaya_id").agg(
    _sum(when(col("eng_count").isNotNull(), col("eng_count")).otherwise(0)).cast("int").alias("engagement_count")
)

df_organic_trends_with_eng = df_organic_trends.join(
    df_topic_engagement,
    on=["date", "topic_id", "wilaya_id"],
    how="left"
).withColumn(
    "engagement_count",
    when(col("engagement_count").isNotNull(), col("engagement_count")).otherwise(lit(0))
)

df_organic_trends_final = df_organic_trends_with_eng.withColumn(
    "trend_type", lit("organic")
).withColumn(
    "event_id", lit(None).cast("string")
).withColumn(
    "reasons_json", to_json(struct(
        col("post_count").alias("posts"),
        col("unique_users").alias("users"),
        col("trend_score").alias("score")
    ))
)

print(f"Organic trends: {df_organic_trends_final.count()}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Combine and Write Results

# COMMAND ----------

from pyspark.sql.functions import explode

run_id = _get_widget("run_id")
dag_id = _get_widget("dag_id")
task_id = _get_widget("task_id")

pipeline_name = "curated_trends"
if dag_id and task_id:
    pipeline_name = f"{dag_id}.{task_id}"

with PipelineContext(pipeline_name, run_id=run_id) as ctx:
    
    # Combine event and organic trends
    df_all_trends = df_event_trends_with_eng.select(
        "date", "topic_id", "wilaya_id", "wilaya_name", "trend_score",
        "trend_type", "event_id", "post_count", "engagement_count", "unique_users"
    ).withColumn(
        "reasons_json", to_json(struct(
            col("post_count").alias("posts"),
            col("unique_users").alias("users"),
            col("event_id").alias("event")
        ))
    ).union(
        df_organic_trends_final.select(
            "date", "topic_id", "wilaya_id", "wilaya_name", "trend_score",
            "trend_type", "event_id", "post_count", "engagement_count", "unique_users", "reasons_json"
        )
    )
    
    output_count = df_all_trends.count()
    print(f"Total trends: {output_count}")
    
    # Write to curated table
    write_to_iceberg(
        df_all_trends,
        catalog="algblogs_catalog",
        database="curated",
        table="topic_trends_daily",
        mode="overwrite",
        partition_by=["date"]
    )
    
    ctx.set_metrics(df_posts.count(), output_count)
    print(f"Successfully wrote {output_count} trends")

# COMMAND ----------

if dbutils is not None:
    dbutils.notebook.exit("Success: Trend intelligence generated")
print("Success: Trend intelligence generated")
