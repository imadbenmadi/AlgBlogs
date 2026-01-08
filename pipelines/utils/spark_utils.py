"""
Shared utility functions for AlgBlogs data pipelines
"""
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, current_timestamp
from typing import Dict, Any
import os


def get_spark_session(app_name: str = "AlgBlogs Pipeline") -> SparkSession:
    """
    Create or get Spark session with Iceberg configurations
    """
    return SparkSession.builder \
        .appName(app_name) \
        .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions") \
        .config("spark.sql.catalog.algblogs_catalog", "org.apache.iceberg.spark.SparkCatalog") \
        .config("spark.sql.catalog.algblogs_catalog.type", "glue") \
        .config("spark.sql.catalog.algblogs_catalog.warehouse", get_s3_warehouse_path()) \
        .config("spark.sql.adaptive.enabled", "true") \
        .config("spark.databricks.delta.optimizeWrite.enabled", "true") \
        .getOrCreate()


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
    full_table_name = f"{catalog}.{database}.{table}"
    
    writer = df.writeTo(full_table_name)
    
    if partition_by:
        writer = writer.partitionedBy(*partition_by)
    
    if mode == "overwrite":
        writer.overwritePartitions()
    else:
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
    full_table_name = f"{catalog}.{database}.{table}"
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
