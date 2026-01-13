# Databricks notebook source
# MAGIC %md
# MAGIC # UC setup debug
# MAGIC Tries to list catalogs and create `algblogs_catalog` + schemas.

# COMMAND ----------

from pyspark.sql import SparkSession

spark = SparkSession.getActiveSession() or SparkSession.builder.getOrCreate()

lines = []


def _collect(query: str):
    lines.append(f"\n--- {query} ---")
    try:
        rows = spark.sql(query).collect()  # type: ignore[name-defined]
        if not rows:
            lines.append("(empty)")
        else:
            for r in rows[:50]:
                lines.append(str(r))
    except Exception as e:
        lines.append(f"FAILED: {e}")


_collect("SHOW CATALOGS")
_collect("SHOW SCHEMAS")

# COMMAND ----------

for stmt in [
    "CREATE CATALOG IF NOT EXISTS algblogs_catalog",
    "CREATE SCHEMA IF NOT EXISTS algblogs_catalog.raw",
    "CREATE SCHEMA IF NOT EXISTS algblogs_catalog.staged",
    "CREATE SCHEMA IF NOT EXISTS algblogs_catalog.enriched",
    "CREATE SCHEMA IF NOT EXISTS algblogs_catalog.curated",
    "CREATE SCHEMA IF NOT EXISTS algblogs_catalog.metadata",
]:
    lines.append(f"\n>>> {stmt}")
    try:
        spark.sql(stmt)
        lines.append("OK")
    except Exception as e:
        lines.append(f"FAILED: {e}")

# COMMAND ----------

_collect("SHOW CATALOGS")
_collect("SHOW SCHEMAS IN algblogs_catalog")

dbutils = globals().get("dbutils")
if dbutils is not None:
    dbutils.notebook.exit("\n".join(lines))
print("\n".join(lines))
