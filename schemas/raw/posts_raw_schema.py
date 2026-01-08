"""
Raw posts schema definition for AlgBlogs platform
"""
from pyspark.sql.types import (
    StructType, StructField, StringType, TimestampType,
    IntegerType, ArrayType
)

posts_raw_schema = StructType([
    StructField("post_id", StringType(), nullable=False),
    StructField("user_id", StringType(), nullable=False),
    StructField("created_at", TimestampType(), nullable=False),
    StructField("wilaya_id", IntegerType(), nullable=False),
    StructField("topic_id", StringType(), nullable=True),
    StructField("tags", ArrayType(StringType()), nullable=True),
    StructField("title", StringType(), nullable=False),
    StructField("body", StringType(), nullable=False),
    StructField("language", StringType(), nullable=False),
    StructField("source", StringType(), nullable=False),  # app_export/seed/etc.
    StructField("ingestion_timestamp", TimestampType(), nullable=False),
])

# Table properties for Iceberg
posts_raw_table_properties = {
    "format-version": "2",
    "write.format.default": "parquet",
    "write.parquet.compression-codec": "snappy",
}

# Partitioning spec
posts_raw_partition_spec = ["date(created_at)"]

# Documentation
posts_raw_description = """
Raw posts data from AlgBlogs platform.
Source: Application database export or seed data.
Immutable, append-only table.
"""

# Example DDL for creating table
posts_raw_ddl = """
CREATE TABLE IF NOT EXISTS algblogs_catalog.raw.posts (
    post_id STRING NOT NULL,
    user_id STRING NOT NULL,
    created_at TIMESTAMP NOT NULL,
    wilaya_id INT NOT NULL,
    topic_id STRING,
    tags ARRAY<STRING>,
    title STRING NOT NULL,
    body STRING NOT NULL,
    language STRING NOT NULL,
    source STRING NOT NULL,
    ingestion_timestamp TIMESTAMP NOT NULL
)
USING iceberg
PARTITIONED BY (days(created_at))
TBLPROPERTIES (
    'format-version' = '2',
    'write.format.default' = 'parquet',
    'write.parquet.compression-codec' = 'snappy'
)
LOCATION 's3://algblogs-lakehouse-prod/raw/posts/'
"""
