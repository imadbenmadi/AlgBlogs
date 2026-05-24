# Databricks notebook source
# MAGIC %md
# MAGIC # Raw to Staged Pipeline - Main Orchestrator
# MAGIC 
# MAGIC This notebook orchestrates all raw-to-staged transformations:
# MAGIC - Posts cleaning
# MAGIC - Comments cleaning
# MAGIC - Engagement events cleaning
# MAGIC - Manual events cleaning

# COMMAND ----------

from pyspark.sql.functions import col, to_date, current_timestamp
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

from pipelines.utils import get_execution_date, get_execution_mode, PipelineContext

# COMMAND ----------

from datetime import datetime, timedelta


def _get_widget(name: str, default: str | None = None):
    try:
        if dbutils is not None:
            return dbutils.widgets.get(name)
    except Exception:
        pass
    return default


def _daterange(start_date: str, end_date: str):
    start = datetime.strptime(start_date, "%Y-%m-%d")
    end = datetime.strptime(end_date, "%Y-%m-%d")
    current = start
    while current <= end:
        yield current.strftime("%Y-%m-%d")
        current = current + timedelta(days=1)


execution_mode = get_execution_mode()
notebook_base_path = _get_widget("notebook_base_path")
run_id = _get_widget("run_id")
dag_id = _get_widget("dag_id")
task_id = _get_widget("task_id")

pipeline_name = "raw_to_staged"
if dag_id and task_id:
    pipeline_name = f"{dag_id}.{task_id}"

if execution_mode == "backfill":
    start_date = _get_widget("start_date")
    end_date = _get_widget("end_date")
    if not start_date or not end_date:
        raise ValueError("Backfill mode requires start_date and end_date widgets")
    execution_dates = list(_daterange(start_date, end_date))
else:
    execution_dates = [get_execution_date()]

print(f"=== Raw to Staged Pipeline ===")
print(f"Execution Dates: {len(execution_dates)}")
print(f"Execution Mode: {execution_mode}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Process Posts

# COMMAND ----------

if dbutils is None:
    raise RuntimeError("This orchestrator expects to run in Databricks (dbutils required)")

common_args = {
    "mode": execution_mode,
    "run_id": run_id,
    "dag_id": dag_id,
}
if notebook_base_path:
    common_args["notebook_base_path"] = notebook_base_path

with PipelineContext(pipeline_name, run_id=run_id) as ctx:
    for execution_date in execution_dates:
        print(f"--- Raw to Staged: {execution_date} ---")

        dbutils.notebook.run(
            "./posts_clean",
            timeout_seconds=3600,
            arguments={"execution_date": execution_date, "task_id": "posts_clean", **common_args},
        )

# COMMAND ----------

# MAGIC %md
# MAGIC ## Process Comments

# COMMAND ----------

        dbutils.notebook.run(
            "./comments_clean",
            timeout_seconds=3600,
            arguments={"execution_date": execution_date, "task_id": "comments_clean", **common_args},
        )

# COMMAND ----------

# MAGIC %md
# MAGIC ## Process Engagement Events

# COMMAND ----------

        dbutils.notebook.run(
            "./engagement_clean",
            timeout_seconds=3600,
            arguments={"execution_date": execution_date, "task_id": "engagement_clean", **common_args},
        )

# COMMAND ----------

# MAGIC %md
# MAGIC ## Process Analytics Events

# COMMAND ----------

        dbutils.notebook.run(
            "./analytics_events_clean",
            timeout_seconds=3600,
            arguments={"execution_date": execution_date, "task_id": "analytics_events_clean", **common_args},
        )

# COMMAND ----------

# MAGIC %md
# MAGIC ## Process Manual Events

# COMMAND ----------

        dbutils.notebook.run(
            "./manual_events_clean",
            timeout_seconds=3600,
            arguments={"execution_date": execution_date, "task_id": "manual_events_clean", **common_args},
        )

# COMMAND ----------

print("=== Raw to Staged Pipeline Completed Successfully ===")
dbutils.notebook.exit("Success")
