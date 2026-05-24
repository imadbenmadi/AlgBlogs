# Databricks notebook source
# MAGIC %md
# MAGIC # Data Quality Validation
# MAGIC 
# MAGIC Runs post-pipeline data quality checks using Spark DataFrames.

# COMMAND ----------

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

from pipelines.utils import DataQualityValidator, PipelineContext

# COMMAND ----------

from pyspark.sql import SparkSession
from pyspark.sql.functions import col

spark = SparkSession.getActiveSession() or SparkSession.builder.getOrCreate()


def _get_widget(name: str, default: str | None = None):
    try:
        if dbutils is not None:
            return dbutils.widgets.get(name)
    except Exception:
        pass
    return default


def _load_table(table_name: str):
    try:
        return spark.table(table_name)
    except Exception as exc:
        raise RuntimeError(f"Failed to load table {table_name}: {exc}")


def _filter_by_execution_date(df, execution_date: str):
    if not execution_date:
        return df
    if "date" in df.columns:
        return df.filter(col("date") == execution_date)
    return df


execution_date = _get_widget("execution_date")
run_id = _get_widget("run_id")
dag_id = _get_widget("dag_id")
task_id = _get_widget("task_id")

pipeline_name = "data_quality_validation"
if dag_id and task_id:
    pipeline_name = f"{dag_id}.{task_id}"

validator = DataQualityValidator(execution_date or "")

# Staged checks
posts_df = _filter_by_execution_date(
    _load_table("algblogs_catalog.staged.posts_clean"), execution_date
)
validator.validate_staged_posts(posts_df)

eng_df = _filter_by_execution_date(
    _load_table("algblogs_catalog.staged.engagement_clean"), execution_date
)
validator.validate_staged_engagement(eng_df)

# Curated checks (minimal)
trends_df = _filter_by_execution_date(
    _load_table("algblogs_catalog.curated.topic_trends_daily"), execution_date
)
validator.validate_curated_trends(trends_df)

with PipelineContext(pipeline_name, run_id=run_id) as ctx:
    results = validator.run_all_checks()

    # Persist report (writes a folder)
    report_path = f"s3://algblogs-lakehouse-prod/dq-reports/{execution_date or 'unknown'}/daily_batch"
    validator.save_report(report_path)

    ctx.set_dq_results(bool(results.get("passed")), report_path)

    if not results["passed"]:
        raise RuntimeError(f"Data quality checks failed: {results['failures']}")

    print("DQ_OK")
