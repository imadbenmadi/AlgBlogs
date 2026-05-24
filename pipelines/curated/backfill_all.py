# Databricks notebook source
# MAGIC %md
# MAGIC # Curated Pipeline - Backfill Orchestrator
# MAGIC
# MAGIC Runs all curated products for either a single execution date (daily) or a date range (backfill).

# COMMAND ----------

from datetime import datetime, timedelta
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

from pipelines.utils import get_execution_date, get_execution_mode, PipelineContext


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

pipeline_name = "curated_backfill"
if dag_id and task_id:
    pipeline_name = f"{dag_id}.{task_id}"

print("=== Curated Backfill Orchestrator ===")
print(f"Mode: {execution_mode}")

if execution_mode == "backfill":
    start_date = _get_widget("start_date")
    end_date = _get_widget("end_date")
    if not start_date or not end_date:
        raise ValueError("Backfill mode requires start_date and end_date widgets")

    dates = list(_daterange(start_date, end_date))
else:
    dates = [get_execution_date()]

print(f"Dates to process: {len(dates)}")

# COMMAND ----------

if dbutils is None:
    raise RuntimeError("This orchestrator expects to run in Databricks (dbutils required)")

common_args = {
    "mode": execution_mode,
    "notebook_base_path": notebook_base_path,
    "run_id": run_id,
    "dag_id": dag_id,
}

with PipelineContext(pipeline_name, run_id=run_id) as ctx:
    for execution_date in dates:
        print(f"--- Curated processing: {execution_date} ---")

        # Trends
        dbutils.notebook.run(
            "./trends",
            timeout_seconds=7200,
            arguments={
                "execution_date": execution_date,
                "task_id": "trends",
                **common_args,
            },
        )

        # Emotion aggregation
        dbutils.notebook.run(
            "./emotion",
            timeout_seconds=7200,
            arguments={
                "execution_date": execution_date,
                "task_id": "emotion",
                **common_args,
            },
        )

        # Moderation flags
        dbutils.notebook.run(
            "./moderation",
            timeout_seconds=7200,
            arguments={
                "execution_date": execution_date,
                "task_id": "moderation",
                **common_args,
            },
        )

        # Community health
        dbutils.notebook.run(
            "./community_health",
            timeout_seconds=7200,
            arguments={
                "execution_date": execution_date,
                "task_id": "community_health",
                **common_args,
            },
        )

        # Feed
        dbutils.notebook.run(
            "./feed",
            timeout_seconds=7200,
            arguments={
                "execution_date": execution_date,
                "task_id": "feed",
                **common_args,
            },
        )

        # Analytics marts (facts)
        dbutils.notebook.run(
            "./analytics_marts",
            timeout_seconds=7200,
            arguments={
                "execution_date": execution_date,
                "task_id": "analytics_marts",
                **common_args,
            },
        )

print("=== Curated pipeline completed successfully ===")
dbutils.notebook.exit("Success")
