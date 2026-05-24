# Databricks notebook source
# MAGIC %md
# MAGIC # Curated Emotion Intelligence Pipeline
# MAGIC
# MAGIC Aggregates emotion signals from enriched posts into a daily, topic-level table.

# COMMAND ----------

from pyspark.sql.functions import (
    col,
    avg,
    count as _count,
    lit,
    greatest,
    stddev_pop,
    when,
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

from schemas.curated.topic_emotion_daily_schema import topic_emotion_daily_ddl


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

spark = get_spark_session("Curated Emotion")

# Ensure target table exists
spark.sql(topic_emotion_daily_ddl)

# COMMAND ----------

df_posts = read_from_iceberg(
    spark,
    catalog="algblogs_catalog",
    database="enriched",
    table="posts_enriched",
    date_filter=execution_date,
)

# If topic_id is missing, keep downstream schema valid.
df_posts = df_posts.withColumn(
    "topic_id",
    when(col("topic_id").isNull() | (col("topic_id") == ""), lit("unknown")).otherwise(col("topic_id")),
)

# Treat missing emotion scores as neutral.
df_posts = df_posts.fillna({
    "anger": 0.0,
    "joy": 0.0,
    "fear": 0.0,
    "sadness": 0.0,
    "neutral": 1.0,
})

emotion_strength = greatest(col("anger"), col("joy"), col("fear"), col("sadness"), col("neutral"))

run_id = _get_widget("run_id")
dag_id = _get_widget("dag_id")
task_id = _get_widget("task_id")

pipeline_name = "curated_emotion"
if dag_id and task_id:
    pipeline_name = f"{dag_id}.{task_id}"

with PipelineContext(pipeline_name, run_id=run_id) as ctx:
    df_daily = df_posts.withColumn("emotion_strength", emotion_strength).groupBy(
        "date",
        "topic_id",
        "wilaya_id",
        "wilaya_name",
    ).agg(
        avg("anger").alias("anger"),
        avg("joy").alias("joy"),
        avg("fear").alias("fear"),
        avg("sadness").alias("sadness"),
        avg("neutral").alias("neutral"),
        stddev_pop("emotion_strength").alias("emotion_volatility"),
        _count(lit(1)).cast("int").alias("sample_size"),
    )

    # narrative_shift_flag is a simple heuristic based on volatility.
    df_daily = df_daily.withColumn(
        "emotion_volatility",
        when(col("emotion_volatility").isNull(), lit(0.0)).otherwise(col("emotion_volatility")),
    ).withColumn(
        "narrative_shift_flag",
        (col("emotion_volatility") > lit(0.15)).cast("boolean"),
    )

    output_count = df_daily.count()
    print(f"Writing {output_count} topic emotion rows")

    write_to_iceberg(
        df_daily.select(
            "date",
            "topic_id",
            "wilaya_id",
            "wilaya_name",
            "anger",
            "joy",
            "fear",
            "sadness",
            "neutral",
            "emotion_volatility",
            "narrative_shift_flag",
            "sample_size",
        ),
        catalog="algblogs_catalog",
        database="curated",
        table="topic_emotion_daily",
        mode="overwrite",
        partition_by=["date"],
    )

    ctx.set_metrics(df_posts.count(), output_count)

# COMMAND ----------

if dbutils is not None:
    dbutils.notebook.exit("Success: Curated emotion generated")
print("Success: Curated emotion generated")
