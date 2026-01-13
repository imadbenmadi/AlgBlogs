"""
Shared utility functions for AlgBlogs data pipelines
"""
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, current_timestamp
from typing import Dict, Any
import os
import datetime


def _is_databricks_runtime() -> bool:
    # Common env vars set on Databricks (including serverless)
    return any(
        os.getenv(k)
        for k in (
            "DATABRICKS_RUNTIME_VERSION",
            "DATABRICKS_CLUSTER_ID",
            "DATABRICKS_WORKSPACE_ID",
        )
    )


def get_spark_session(app_name: str = "AlgBlogs Pipeline") -> SparkSession:
    """
    Create or get Spark session with Iceberg configurations
    """
    # In Databricks (especially Serverless / Spark Connect), a SparkSession is
    # typically already running and builder configs may not be applied.
    spark = SparkSession.getActiveSession()
    if spark is None:
        spark = SparkSession.builder.appName(app_name).getOrCreate()

    # IMPORTANT:
    # - On Databricks with Unity Catalog, `algblogs_catalog` should refer to the UC catalog.
    #   Do NOT override it with a Glue/Iceberg SparkCatalog, otherwise serverless runs will
    #   try to access S3 directly (403s) instead of using UC external locations.
    # - For non-Databricks execution, keep the Glue-backed Iceberg config as a best-effort.

    iceberg_conf = {
        "spark.sql.adaptive.enabled": "true",
        "spark.databricks.delta.optimizeWrite.enabled": "true",
    }

    if not _is_databricks_runtime():
        iceberg_conf.update(
            {
                "spark.sql.extensions": "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions",
                "spark.sql.catalog.algblogs_catalog": "org.apache.iceberg.spark.SparkCatalog",
                "spark.sql.catalog.algblogs_catalog.type": "glue",
                "spark.sql.catalog.algblogs_catalog.warehouse": get_s3_warehouse_path(),
            }
        )

    for key, value in iceberg_conf.items():
        try:
            spark.conf.set(key, value)
        except Exception:
            # Some configs (notably extensions) may be locked on managed runtimes.
            # Best-effort: set what we can.
            pass

    return spark


def get_s3_warehouse_path() -> str:
    """Get S3 warehouse path from environment or default"""
    return os.getenv("S3_WAREHOUSE_PATH", "s3://algblogs-lakehouse-prod/")


def get_glue_database() -> str:
    """Get Glue database name from environment or default"""
    return os.getenv("GLUE_DATABASE", "algblogs_prod")


def write_to_iceberg(
    df,
    catalog: str,
    database: str,
    table: str,
    mode: str = "append",
    partition_by: list = None
):
    """
    Write DataFrame to Iceberg table
    
    Args:
        df: Spark DataFrame
        catalog: Catalog name (e.g., 'algblogs_catalog')
        database: Database name (e.g., 'raw', 'staged', 'curated')
        table: Table name
        mode: Write mode ('append', 'overwrite')
        partition_by: List of partition columns
    """
    def _format_sql_literal(value: Any) -> str:
        if value is None:
            return "NULL"
        if isinstance(value, datetime.datetime):
            # Use seconds precision for broad compatibility.
            return f"TIMESTAMP '{value.replace(microsecond=0).isoformat(sep=' ')}'"
        if isinstance(value, datetime.date):
            return f"DATE '{value.isoformat()}'"
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, (int, float)):
            return str(value)
        escaped = str(value).replace("'", "''")
        return f"'{escaped}'"

    full_table_name = f"`{catalog}`.`{database}`.`{table}`"

    # NOTE: DataFrameWriterV2.partitionedBy(...) is intended for table creation.
    # When writing into existing tables (Delta/Iceberg), specifying partitioning
    # can cause provider-specific behavior. We avoid it here and rely on the
    # table's existing partitioning/clustering.
    writer = df.writeTo(full_table_name)

    if mode == "overwrite":
        # Preferred path for Iceberg (and some Delta tables): dynamic partition overwrite.
        try:
            writer.overwritePartitions()
            return
        except Exception:
            # Fallback path for Delta tables with Liquid clustering, where dynamic
            # partition overwrite is rejected.
            if partition_by:
                spark = df.sparkSession
                partition_col = partition_by[0]

                distinct_values = [r[0] for r in df.select(partition_col).distinct().collect()]
                if len(distinct_values) == 0:
                    # Nothing to write (common for daily runs on dates with no data).
                    return
                # Keep this safe: if a backfill touches many partitions, do a full overwrite.
                if 1 <= len(distinct_values) <= 100:
                    values_sql = ", ".join(_format_sql_literal(v) for v in distinct_values)
                    if len(distinct_values) == 1 and distinct_values[0] is None:
                        spark.sql(f"DELETE FROM {full_table_name} WHERE `{partition_col}` IS NULL")
                    else:
                        spark.sql(
                            f"DELETE FROM {full_table_name} WHERE `{partition_col}` IN ({values_sql})"
                        )
                    df.writeTo(full_table_name).append()
                    return

            # Last resort: full overwrite.
            # Spark Connect's DataFrameWriterV2.overwrite requires a condition.
            # Use v1 writer for full table overwrite.
            df.write.mode("overwrite").saveAsTable(f"{catalog}.{database}.{table}")
            return

    writer.append()


def read_from_iceberg(
    spark: SparkSession,
    catalog: str,
    database: str,
    table: str,
    date_filter: str = None
):
    """
    Read from Iceberg table with optional date filter
    
    Args:
        spark: Spark session
        catalog: Catalog name
        database: Database name
        table: Table name
        date_filter: Date filter in YYYY-MM-DD format
    
    Returns:
        Spark DataFrame
    """
    full_table_name = f"`{catalog}`.`{database}`.`{table}`"
    df = spark.table(full_table_name)
    
    if date_filter:
        df = df.filter(col("date") == date_filter)
    
    return df


def read_from_s3_raw(
    spark: SparkSession,
    path: str,
    format: str = "json",
    schema = None
):
    """
    Read raw data from S3
    
    Args:
        spark: Spark session
        path: S3 path
        format: File format (json, csv, parquet)
        schema: Optional schema
    
    Returns:
        Spark DataFrame
    """
    reader = spark.read.format(format)
    
    if schema:
        reader = reader.schema(schema)
    
    return reader.load(path)


def add_processing_metadata(df):
    """
    Add processing metadata columns
    """
    return df.withColumn("processing_timestamp", current_timestamp())


def get_execution_date() -> str:
    """
    Get execution date from Databricks widgets or default to today
    """
    try:
        from pyspark.dbutils import DBUtils
        spark = SparkSession.getActiveSession()
        dbutils = DBUtils(spark)
        return dbutils.widgets.get("execution_date")
    except:
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d")


def get_execution_mode() -> str:
    """
    Get execution mode from Databricks widgets (daily or backfill)
    """
    try:
        from pyspark.dbutils import DBUtils
        spark = SparkSession.getActiveSession()
        dbutils = DBUtils(spark)
        return dbutils.widgets.get("mode")
    except:
        return "daily"
