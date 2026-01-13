"""
Raw analytics events schema definition for AlgBlogs platform.

These are canonical product/admin events emitted by the API and clients.
They are append-only JSONL records written to s3://.../raw/analytics_events/ (or local fallback).
"""

from pyspark.sql.types import (
    StructType,
    StructField,
    StringType,
    TimestampType,
    IntegerType,
)

analytics_events_raw_schema = StructType(
    [
        StructField("id", StringType(), nullable=False),
        StructField("event_name", StringType(), nullable=False),
        StructField("user_id", StringType(), nullable=True),
        StructField("session_id", StringType(), nullable=True),
        StructField("surface", StringType(), nullable=True),
        StructField("post_id", StringType(), nullable=True),
        StructField("comment_id", StringType(), nullable=True),
        StructField("topic_id", StringType(), nullable=True),
        StructField("position", IntegerType(), nullable=True),
        StructField("ranking_reason", StringType(), nullable=True),
        StructField("experiment", StringType(), nullable=True),  # JSON
        StructField("properties", StringType(), nullable=True),  # JSON
        StructField("ip", StringType(), nullable=True),
        StructField("user_agent", StringType(), nullable=True),
        StructField("created_at", TimestampType(), nullable=False),
        StructField("source", StringType(), nullable=True),
        # Present when ingesting via streaming/Autoloader; may be null for simple batch reads.
        StructField("ingestion_timestamp", TimestampType(), nullable=True),
    ]
)

analytics_events_raw_table_properties = {
    "format-version": "2",
    "write.format.default": "parquet",
}

analytics_events_raw_partition_spec = ["date(created_at)", "event_name"]

analytics_events_raw_ddl = """
CREATE TABLE IF NOT EXISTS `algblogs_catalog`.`raw`.`analytics_events` (
    id STRING NOT NULL,
    event_name STRING NOT NULL,
    user_id STRING,
    session_id STRING,
    surface STRING,
    post_id STRING,
    comment_id STRING,
    topic_id STRING,
    position INT,
    ranking_reason STRING,
    experiment STRING,
    properties STRING,
    ip STRING,
    user_agent STRING,
    created_at TIMESTAMP NOT NULL,
    source STRING,
    ingestion_timestamp TIMESTAMP
)
USING iceberg
PARTITIONED BY (days(created_at), event_name)
TBLPROPERTIES (
    'format-version' = '2',
    'write.format.default' = 'parquet'
)
LOCATION 's3://algblogs-lakehouse-prod/raw/analytics_events/'
"""
