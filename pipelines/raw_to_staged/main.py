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
sys.path.append('/Workspace/Repos/AlgBlogs')

from pipelines.utils import get_execution_date, get_execution_mode, PipelineContext

# COMMAND ----------

execution_date = get_execution_date()
execution_mode = get_execution_mode()

print(f"=== Raw to Staged Pipeline ===")
print(f"Execution Date: {execution_date}")
print(f"Execution Mode: {execution_mode}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Process Posts

# COMMAND ----------

dbutils.notebook.run(
    "./posts_clean",
    timeout_seconds=3600,
    arguments={"execution_date": execution_date, "mode": execution_mode}
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Process Comments

# COMMAND ----------

dbutils.notebook.run(
    "./comments_clean",
    timeout_seconds=3600,
    arguments={"execution_date": execution_date, "mode": execution_mode}
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Process Engagement Events

# COMMAND ----------

dbutils.notebook.run(
    "./engagement_clean",
    timeout_seconds=3600,
    arguments={"execution_date": execution_date, "mode": execution_mode}
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Process Manual Events

# COMMAND ----------

dbutils.notebook.run(
    "./manual_events_clean",
    timeout_seconds=3600,
    arguments={"execution_date": execution_date, "mode": execution_mode}
)

# COMMAND ----------

print("=== Raw to Staged Pipeline Completed Successfully ===")
dbutils.notebook.exit("Success")
