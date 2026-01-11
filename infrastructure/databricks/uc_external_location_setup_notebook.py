# Databricks notebook source
# MAGIC %md
# MAGIC # UC External Location setup
# MAGIC
# MAGIC Creates a **Storage Credential** and **External Location** for the AlgBlogs lakehouse S3 bucket.
# MAGIC
# MAGIC This is required for serverless workloads to access paths like:
# MAGIC - `s3://algblogs-lakehouse-prod/raw/...`
# MAGIC - `s3://algblogs-lakehouse-prod/staged/...`

# COMMAND ----------

from pyspark.sql import SparkSession

spark = SparkSession.getActiveSession() or SparkSession.builder.getOrCreate()

dbutils = globals().get("dbutils")

# COMMAND ----------

# Widgets (safe defaults)
if dbutils is not None:
    dbutils.widgets.text("aws_iam_role_arn", "", "AWS IAM role ARN")
    dbutils.widgets.text("storage_credential_name", "algblogs_storage_credential", "Storage Credential name")
    dbutils.widgets.text("external_location_name", "algblogs_lakehouse_prod", "External Location name")
    dbutils.widgets.text("bucket_url", "s3://algblogs-lakehouse-prod/", "Bucket URL")
    dbutils.widgets.text("principal", "account users", "Principal (user/group/sp)")
    dbutils.widgets.text("catalog_name", "algblogs_catalog", "UC catalog")


def _w(name: str, default: str = "") -> str:
    if dbutils is None:
        return default
    try:
        return dbutils.widgets.get(name)
    except Exception:
        return default


aws_iam_role_arn = _w("aws_iam_role_arn").strip()
storage_credential_name = _w("storage_credential_name", "algblogs_storage_credential").strip()
external_location_name = _w("external_location_name", "algblogs_lakehouse_prod").strip()
bucket_url = _w("bucket_url", "s3://algblogs-lakehouse-prod/").strip()
principal = _w("principal", "account users").strip()
catalog_name = _w("catalog_name", "algblogs_catalog").strip()

lines: list[str] = []


def _run(stmt: str):
    lines.append(f"\n>>> {stmt}")
    try:
        spark.sql(stmt)
        lines.append("OK")
    except Exception as e:
        lines.append(f"FAILED: {e}")


def _collect(stmt: str, limit: int = 50):
    lines.append(f"\n--- {stmt} ---")
    try:
        rows = spark.sql(stmt).collect()
        if not rows:
            lines.append("(empty)")
            return
        for r in rows[:limit]:
            lines.append(str(r))
    except Exception as e:
        lines.append(f"FAILED: {e}")


# COMMAND ----------

_collect("SHOW CATALOGS")
_collect("SHOW EXTERNAL LOCATIONS")
_collect("SHOW STORAGE CREDENTIALS")

# COMMAND ----------

if not aws_iam_role_arn:
    lines.append(
        "\nERROR: aws_iam_role_arn is empty. Provide an IAM role ARN that Databricks Unity Catalog can assume."
    )
else:
    _run(
        "CREATE STORAGE CREDENTIAL IF NOT EXISTS {name} WITH IAM_ROLE '{role}'".format(
            name=storage_credential_name, role=aws_iam_role_arn
        )
    )

    _run(
        "CREATE EXTERNAL LOCATION IF NOT EXISTS {loc} URL '{url}' WITH (STORAGE CREDENTIAL {cred})".format(
            loc=external_location_name,
            url=bucket_url.rstrip("/") + "/",
            cred=storage_credential_name,
        )
    )

    # Grants (principal must be UC-resolvable)
    _run(
        "GRANT READ FILES, WRITE FILES ON EXTERNAL LOCATION {loc} TO `{p}`".format(
            loc=external_location_name, p=principal
        )
    )
    _run(
        "GRANT CREATE EXTERNAL TABLE ON EXTERNAL LOCATION {loc} TO `{p}`".format(
            loc=external_location_name, p=principal
        )
    )

    # Catalog/schema usage grants (best-effort)
    _run("GRANT USE CATALOG ON CATALOG {c} TO `{p}`".format(c=catalog_name, p=principal))
    for schema in ["raw", "staged", "enriched", "curated", "metadata"]:
        _run(
            "GRANT USE SCHEMA, CREATE TABLE ON SCHEMA {c}.{s} TO `{p}`".format(
                c=catalog_name, s=schema, p=principal
            )
        )

# COMMAND ----------

_collect("SHOW EXTERNAL LOCATIONS")
_collect("SHOW STORAGE CREDENTIALS")

# COMMAND ----------

if dbutils is not None:
    dbutils.notebook.exit("\n".join(lines))
print("\n".join(lines))
