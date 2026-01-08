# Databricks notebook source
# MAGIC %md
# MAGIC # Raw to Staged Pipeline - Comments Cleaning

# COMMAND ----------

from pyspark.sql.functions import (
    col,
    to_date,
    length,
    size,
    split,
    trim,
    current_timestamp,
    row_number,
    when,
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

from schemas.raw.comments_raw_schema import comments_raw_schema
from schemas.staged.comments_clean_schema import comments_clean_ddl
from schemas.staged.posts_clean_schema import ALGERIA_WILAYAS

# COMMAND ----------

execution_date = get_execution_date()
execution_mode = get_execution_mode()

spark = get_spark_session("Comments Raw to Staged")

# Ensure target table exists
spark.sql(comments_clean_ddl)

raw_comments_path = "s3://algblogs-lakehouse-prod/raw/comments/"

# COMMAND ----------

try:
    df_raw = (
        spark.read.format("json")
        .schema(comments_raw_schema)
        .load(raw_comments_path)
    )

    if execution_mode == "daily":
        df_raw = df_raw.filter(to_date(col("created_at")) == execution_date)

    raw_count = df_raw.count()
    print(f"Raw comments read: {raw_count}")
except Exception as e:
    print(f"Error reading raw comments: {e}")
    raise

# COMMAND ----------

with PipelineContext("comments_raw_to_staged") as ctx:
    window_spec = Window.partitionBy("comment_id").orderBy(col("ingestion_timestamp").desc())
    df_dedup = (
        df_raw.withColumn("row_num", row_number().over(window_spec))
        .filter(col("row_num") == 1)
        .drop("row_num")
    )

    df_with_date = df_dedup.withColumn("date", to_date(col("created_at")))

    wilaya_expr = None
    for wid, wname in ALGERIA_WILAYAS.items():
        wilaya_expr = when(col("wilaya_id") == wid, wname) if wilaya_expr is None else wilaya_expr.when(col("wilaya_id") == wid, wname)

    df_with_wilaya = df_with_date.withColumn("wilaya_name", wilaya_expr)

    df_with_metrics = df_with_wilaya.withColumn("content_length", length(col("body"))).withColumn(
        "word_count", size(split(trim(col("body")), "\\s+"))
    )

    df_final = df_with_metrics.withColumn("processing_timestamp", current_timestamp()).select(
        "comment_id",
        "post_id",
        "user_id",
        "created_at",
        "date",
        "wilaya_id",
        "wilaya_name",
        "body",
        "language",
        "content_length",
        "word_count",
        "processing_timestamp",
    )

    clean_count = df_final.count()
    ctx.set_metrics(raw_count, clean_count)

    write_to_iceberg(
        df_final,
        catalog="algblogs_catalog",
        database="staged",
        table="comments_clean",
        mode="overwrite",
        partition_by=["date"],
    )

    print(f"Wrote staged.comments_clean: {clean_count}")

# COMMAND ----------

if dbutils is not None:
    dbutils.notebook.exit("Success: comments cleaned")
print("Success: comments cleaned")
