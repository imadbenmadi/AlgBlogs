"""
Raw comments schema definition for AlgBlogs platform
"""
from pyspark.sql.types import (
    StructType, StructField, StringType, TimestampType, IntegerType
)

comments_raw_schema = StructType([
    StructField("comment_id", StringType(), nullable=False),
    StructField("post_id", StringType(), nullable=False),
    StructField("user_id", StringType(), nullable=False),
    StructField("created_at", TimestampType(), nullable=False),
    StructField("wilaya_id", IntegerType(), nullable=False),
    StructField("body", StringType(), nullable=False),
    StructField("language", StringType(), nullable=False),
    StructField("ingestion_timestamp", TimestampType(), nullable=False),
])

comments_raw_table_properties = {
    "format-version": "2",
    "write.format.default": "parquet",
    "write.parquet.compression-codec": "snappy",
}

comments_raw_partition_spec = ["date(created_at)"]

comments_raw_description = """
Raw comments data from AlgBlogs platform.
Source: Application database export or event stream.
Immutable, append-only table.
"""

comments_raw_ddl = """
CREATE TABLE IF NOT EXISTS algblogs_catalog.raw.comments (
    comment_id STRING NOT NULL,
    post_id STRING NOT NULL,
    user_id STRING NOT NULL,
    created_at TIMESTAMP NOT NULL,
    wilaya_id INT NOT NULL,
    body STRING NOT NULL,
    language STRING NOT NULL,
    ingestion_timestamp TIMESTAMP NOT NULL
)
USING iceberg
PARTITIONED BY (days(created_at))
TBLPROPERTIES (
    'format-version' = '2',
    'write.format.default' = 'parquet',
    'write.parquet.compression-codec' = 'snappy'
)
LOCATION 's3://algblogs-lakehouse-prod/raw/comments/'
"""
