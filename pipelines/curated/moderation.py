# Databricks notebook source
# MAGIC %md
# MAGIC # Curated Moderation Flags Pipeline
# MAGIC
# MAGIC Generates moderation flags for posts and comments.
# MAGIC
# MAGIC Note: this implementation uses a lightweight heuristic based on emotion signals as a placeholder.

# COMMAND ----------

from pyspark.sql.functions import (
    col,
    lit,
    greatest,
    when,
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
    read_from_iceberg,
    write_to_iceberg,
    PipelineContext,
)

from schemas.curated.moderation_flags_schema import moderation_flags_ddl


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

spark = get_spark_session("Curated Moderation")

# Ensure target table exists
spark.sql(moderation_flags_ddl)

# COMMAND ----------

df_posts = read_from_iceberg(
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


# Comments don't have topic_id; still can be moderated.
df_comments = read_from_iceberg(
    spark,
    catalog="algblogs_catalog",
    database="enriched",
    table="comments_enriched",
    date_filter=execution_date,
).fillna({
    "anger": 0.0,
    "joy": 0.0,
    "fear": 0.0,
    "sadness": 0.0,
    "neutral": 1.0,
})

# Heuristic scoring
# - toxicity_score: anger
# - hate_score: 0.0 (placeholder)
# - violence_score: fear
# - max_score: max of emotion dimensions
# - decision: approved/flagged/blocked based on max_score

def _with_scores(df, content_type, id_col):
    max_score = greatest(col("anger"), col("fear"), col("sadness"), col("neutral"), col("joy"))
    scored = df.select(
        col("date"),
        lit(content_type).alias("content_type"),
        col(id_col).alias("content_id"),
        col("anger").cast("double").alias("toxicity_score"),
        lit(0.0).cast("double").alias("hate_score"),
        col("fear").cast("double").alias("violence_score"),
        max_score.cast("double").alias("max_score"),
    )

    scored = scored.withColumn(
        "decision",
        when(col("max_score") >= lit(0.95), lit("blocked"))
        .when(col("max_score") >= lit(0.80), lit("flagged"))
        .otherwise(lit("approved")),
    ).withColumn(
        "model_version",
        lit("heuristic_v1"),
    ).withColumn(
        "created_at",
        current_timestamp(),
    )

    return scored


run_id = _get_widget("run_id")
dag_id = _get_widget("dag_id")
task_id = _get_widget("task_id")

pipeline_name = "curated_moderation"
if dag_id and task_id:
    pipeline_name = f"{dag_id}.{task_id}"

with PipelineContext(pipeline_name, run_id=run_id) as ctx:
    posts_flags = _with_scores(df_posts, "post", "post_id")
    comments_flags = _with_scores(df_comments, "comment", "comment_id")

    df_flags = posts_flags.unionByName(comments_flags)

    output_count = df_flags.count()
    print(f"Writing {output_count} moderation flag rows")

    write_to_iceberg(
        df_flags,
        catalog="algblogs_catalog",
        database="curated",
        table="moderation_flags",
        mode="overwrite",
        partition_by=["date", "decision"],
    )

    ctx.set_metrics(df_posts.count() + df_comments.count(), output_count)

# COMMAND ----------

if dbutils is not None:
    dbutils.notebook.exit("Success: Moderation flags generated")
print("Success: Moderation flags generated")
