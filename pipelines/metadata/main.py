# Databricks notebook source
# MAGIC %md
# MAGIC # Record Pipeline Metadata
# MAGIC 
# MAGIC Writes pipeline run metadata into the Iceberg tracking table.

# COMMAND ----------

import sys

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

from pipelines.utils.metadata import record_pipeline_metadata


def _get_widget(name: str, default: str | None = None):
    try:
        if dbutils is not None:
            return dbutils.widgets.get(name)
    except Exception:
        pass
    return default


run_id = _get_widget("run_id")
execution_date = _get_widget("execution_date")
dag_id = _get_widget("dag_id", "algblogs_daily_batch_pipeline")
status = _get_widget("status", "SUCCESS")

record_pipeline_metadata(
    {
        "run_id": run_id,
        "pipeline_name": dag_id,
        "execution_date": execution_date,
        "status": status,
    }
)

print("METADATA_OK")
