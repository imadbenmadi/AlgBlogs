"""
Raw engagement events schema definition for AlgBlogs platform
"""
from pyspark.sql.types import (
    StructType, StructField, StringType, TimestampType, IntegerType
)

engagement_events_raw_schema = StructType([
    StructField("event_id", StringType(), nullable=False),
    StructField("event_type", StringType(), nullable=False),  # view/upvote/downvote/report/comment/share
    StructField("post_id", StringType(), nullable=False),
    StructField("user_id", StringType(), nullable=False),
    StructField("created_at", TimestampType(), nullable=False),
    StructField("wilaya_id", IntegerType(), nullable=False),
    StructField("metadata", StringType(), nullable=True),  # JSON string
    StructField("ingestion_timestamp", TimestampType(), nullable=False),
])

engagement_events_raw_table_properties = {
    "format-version": "2",
    "write.format.default": "parquet",
    "write.parquet.compression-codec": "snappy",
}

engagement_events_raw_partition_spec = ["date(created_at)", "event_type"]

engagement_events_raw_description = """
Raw engagement events from AlgBlogs platform.
Source: Event stream or database snapshots.
Event types: view, upvote, downvote, report, comment, share
Immutable, append-only table.
"""

# Valid event types
VALID_EVENT_TYPES = [
    "view",
    "upvote",
    "downvote",
    "report",
    "comment",
    "share"
]

engagement_events_raw_ddl = """
CREATE TABLE IF NOT EXISTS algblogs_catalog.raw.engagement_events (
    event_id STRING NOT NULL,
    event_type STRING NOT NULL,
    post_id STRING NOT NULL,
    user_id STRING NOT NULL,
    created_at TIMESTAMP NOT NULL,
    wilaya_id INT NOT NULL,
    metadata STRING,
    ingestion_timestamp TIMESTAMP NOT NULL
)
USING iceberg
PARTITIONED BY (days(created_at), event_type)
TBLPROPERTIES (
    'format-version' = '2',
    'write.format.default' = 'parquet',
    'write.parquet.compression-codec' = 'snappy'
)
LOCATION 's3://algblogs-lakehouse-prod/raw/engagement_events/'
"""
