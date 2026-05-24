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

full_table_name = "`algblogs_catalog`.`staged`.`comments_clean`"

# Ensure target table exists with the expected schema.
try:
    from pyspark.sql.types import DateType

    should_recreate = False

    try:
        ddl = "\n".join(r[0] for r in spark.sql(f"SHOW CREATE TABLE {full_table_name}").collect()).lower()
        if "using iceberg" not in ddl:
            should_recreate = True
    except Exception:
        pass

    existing_schema = spark.table(full_table_name).schema
    existing_date_type = next((f.dataType for f in existing_schema.fields if f.name == "date"), None)
    if existing_date_type is not None and not isinstance(existing_date_type, DateType):
        should_recreate = True

    if should_recreate:
        spark.sql(f"DROP TABLE IF EXISTS {full_table_name}")
except Exception:
    pass

spark.sql(comments_clean_ddl)

raw_comments_path = "s3://algblogs-lakehouse-prod/raw/comments/"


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
    if not _path_exists(raw_comments_path):
        print(f"No raw comments found at {raw_comments_path}; continuing with 0 records.")
        df_raw = spark.createDataFrame([], comments_raw_schema)
    else:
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

pipeline_name = "comments_raw_to_staged"
if dag_id and task_id:
    pipeline_name = f"{dag_id}.{task_id}"

with PipelineContext(pipeline_name, run_id=run_id) as ctx:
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
