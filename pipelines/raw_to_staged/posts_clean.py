# Databricks notebook source
# MAGIC %md
# MAGIC # Raw to Staged Pipeline - Posts Cleaning
# MAGIC 
# MAGIC This notebook cleans and standardizes raw posts data:
# MAGIC - Schema enforcement
# MAGIC - Deduplication
# MAGIC - Timestamp normalization
# MAGIC - Wilaya name enrichment
# MAGIC - Content metrics calculation

# COMMAND ----------

# MAGIC %pip install great-expectations

# COMMAND ----------

from pyspark.sql.functions import (
    col, to_date, length, size, split, trim, regexp_replace,
    current_timestamp, row_number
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
    get_spark_session, get_execution_date, get_execution_mode,
    write_to_iceberg, read_from_s3_raw, PipelineContext
)
from schemas.raw.posts_raw_schema import posts_raw_schema
from schemas.staged.posts_clean_schema import ALGERIA_WILAYAS
from schemas.staged.posts_clean_schema import posts_clean_ddl

# COMMAND ----------

# Get execution parameters
execution_date = get_execution_date()
execution_mode = get_execution_mode()

print(f"Execution Date: {execution_date}")
print(f"Execution Mode: {execution_mode}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Read Raw Posts Data

# COMMAND ----------

spark = get_spark_session("Posts Raw to Staged")

# Ensure target table exists
spark.sql(posts_clean_ddl)

# Read from raw S3 location
raw_posts_path = f"s3://algblogs-lakehouse-prod/raw/posts/"

try:
    df_raw = spark.read.format("json") \
        .schema(posts_raw_schema) \
        .load(raw_posts_path)
    
    # Filter by execution date if in daily mode
    if execution_mode == "daily":
        df_raw = df_raw.filter(to_date(col("created_at")) == execution_date)
    
    raw_count = df_raw.count()
    print(f"Raw records read: {raw_count}")
    
except Exception as e:
    print(f"Error reading raw data: {e}")
    raise

# COMMAND ----------

# MAGIC %md
# MAGIC ## Data Cleaning and Transformation

# COMMAND ----------

with PipelineContext("posts_raw_to_staged") as ctx:
    
    # 1. Deduplicate by post_id (keep latest)
    window_spec = Window.partitionBy("post_id").orderBy(col("ingestion_timestamp").desc())
    df_dedup = df_raw.withColumn("row_num", row_number().over(window_spec)) \
        .filter(col("row_num") == 1) \
        .drop("row_num")
    
    # 2. Add date column for partitioning
    df_with_date = df_dedup.withColumn("date", to_date(col("created_at")))
    
    # 3. Add wilaya name
    from pyspark.sql.functions import when
    
    wilaya_mapping = ALGERIA_WILAYAS
    wilaya_expr = None
    for wid, wname in wilaya_mapping.items():
        if wilaya_expr is None:
            wilaya_expr = when(col("wilaya_id") == wid, wname)
        else:
            wilaya_expr = wilaya_expr.when(col("wilaya_id") == wid, wname)
    
    df_with_wilaya = df_with_date.withColumn("wilaya_name", wilaya_expr)
    
    # 4. Calculate content metrics
    df_with_metrics = df_with_wilaya \
        .withColumn("content_length", length(col("body"))) \
        .withColumn("word_count", size(split(trim(col("body")), "\\s+")))
    
    # 5. Add processing timestamp
    df_clean = df_with_metrics.withColumn("processing_timestamp", current_timestamp())
    
    # 6. Select and order columns
    df_final = df_clean.select(
        "post_id",
        "user_id",
        "created_at",
        "date",
        "wilaya_id",
        "wilaya_name",
        "topic_id",
        "tags",
        "title",
        "body",
        "language",
        "source",
        "content_length",
        "word_count",
        "processing_timestamp"
    )
    
    clean_count = df_final.count()
    print(f"Clean records: {clean_count}")
    
    # Set metrics
    ctx.set_metrics(raw_count, clean_count)
    
    # Write to staged Iceberg table
    write_to_iceberg(
        df_final,
        catalog="algblogs_catalog",
        database="staged",
        table="posts_clean",
        mode="overwrite",
        partition_by=["date"]
    )
    
    print(f"Successfully wrote {clean_count} records to staged.posts_clean")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Data Quality Validation

# COMMAND ----------

from pipelines.utils import DataQualityValidator

validator = DataQualityValidator(execution_date)
dq_result = validator.validate_staged_posts(df_final)

print(f"Data Quality Check: {'PASSED' if dq_result['passed'] else 'FAILED'}")
print(f"Validations: {dq_result['validations']}")

if not dq_result['passed']:
    print("WARNING: Data quality checks failed!")
    # Save DQ report
    dq_report_path = f"s3://algblogs-lakehouse-prod/dq-reports/posts_clean/{execution_date}/"
    validator.save_report(dq_report_path)

# COMMAND ----------

dbutils.notebook.exit(f"Success: {clean_count} records processed")
