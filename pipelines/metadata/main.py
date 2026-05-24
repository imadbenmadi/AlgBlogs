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
status = _get_widget("status", "success")
dq_passed_raw = _get_widget("dq_passed")
dq_report_path = _get_widget("dq_report_path")


def _parse_bool(value: str | None):
    if value is None:
        return None
    s = str(value).strip().lower()
    if s in {"true", "1", "yes", "y", "passed", "success"}:
        return True
    if s in {"false", "0", "no", "n", "failed", "failure"}:
        return False
    return None


dq_passed = _parse_bool(dq_passed_raw)

record_pipeline_metadata(
    {
        "run_id": run_id,
        "pipeline_name": dag_id,
        "execution_date": execution_date,
        "status": status,
        "dq_passed": dq_passed,
        "dq_report_path": dq_report_path,
    }
)

print("METADATA_OK")
