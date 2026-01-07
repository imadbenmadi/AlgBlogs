# Databricks notebook source
# MAGIC %md
# MAGIC # Enrichment Pipeline - Main Orchestrator
# MAGIC 
# MAGIC Orchestrates all enrichment processes:
# MAGIC - Emotion classification
# MAGIC - Topic normalization

# COMMAND ----------

import sys
sys.path.append('/Workspace/Repos/AlgBlogs')

from pipelines.utils import get_execution_date, get_execution_mode

# COMMAND ----------

execution_date = get_execution_date()
execution_mode = get_execution_mode()

print(f"=== Enrichment Pipeline ===")
print(f"Execution Date: {execution_date}")

# COMMAND ----------

# Run emotion classification
dbutils.notebook.run(
    "./emotion_classification",
    timeout_seconds=7200,
    arguments={"execution_date": execution_date}
)

# COMMAND ----------

# Run topic normalization
dbutils.notebook.run(
    "./topic_normalization",
    timeout_seconds=3600,
    arguments={"execution_date": execution_date}
)

# COMMAND ----------

print("=== Enrichment Pipeline Completed Successfully ===")
dbutils.notebook.exit("Success")
