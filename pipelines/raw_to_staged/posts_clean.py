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

full_table_name = "`algblogs_catalog`.`staged`.`posts_clean`"

# Ensure target table exists with the expected schema.
# Some historic runs may have created the table with `date` as STRING (Delta),
# which cannot always be altered safely. For overwrite pipelines, it's safe to
# drop + recreate from raw.
try:
    from pyspark.sql.types import DateType

    should_recreate = False

    # Check provider via SHOW CREATE TABLE (works across providers).
    try:
        ddl = "\n".join(r[0] for r in spark.sql(f"SHOW CREATE TABLE {full_table_name}").collect()).lower()
        if "using iceberg" not in ddl:
            should_recreate = True
    except Exception:
        # If SHOW CREATE TABLE fails, fall back to schema-only checks.
        pass

    existing_schema = spark.table(full_table_name).schema
    existing_date_type = next((f.dataType for f in existing_schema.fields if f.name == "date"), None)
    if existing_date_type is not None and not isinstance(existing_date_type, DateType):
        should_recreate = True

    if should_recreate:
        spark.sql(f"DROP TABLE IF EXISTS {full_table_name}")
except Exception:
    # Table doesn't exist or can't be inspected; proceed to create.
    pass

spark.sql(posts_clean_ddl)

# Read from raw S3 location
raw_posts_path = f"s3://algblogs-lakehouse-prod/raw/posts/"


def _path_exists(path: str) -> bool:
    if dbutils is None:
        return True
    try:
        dbutils.fs.ls(path)
        return True
    except Exception:
        return False

try:
    if not _path_exists(raw_posts_path):
        print(f"No raw posts found at {raw_posts_path}; continuing with 0 records.")
        df_raw = spark.createDataFrame([], posts_raw_schema)
    else:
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

pipeline_name = "posts_raw_to_staged"
if dag_id and task_id:
    pipeline_name = f"{dag_id}.{task_id}"

with PipelineContext(pipeline_name, run_id=run_id) as ctx:
    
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
