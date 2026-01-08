"""
Raw manual events schema definition for AlgBlogs platform
Admin-controlled events for trend detection
"""
from pyspark.sql.types import (
    StructType, StructField, StringType, TimestampType,
    IntegerType, ArrayType
)

manual_events_raw_schema = StructType([
    StructField("event_id", StringType(), nullable=False),
    StructField("event_type", StringType(), nullable=False),  # football/politics/local
    StructField("title", StringType(), nullable=False),
    StructField("start_time", TimestampType(), nullable=False),
    StructField("end_time", TimestampType(), nullable=True),
    StructField("wilaya_id", IntegerType(), nullable=True),  # nullable for national events
    StructField("keywords", ArrayType(StringType()), nullable=False),
    StructField("priority", IntegerType(), nullable=False),  # 1-5 scale
    StructField("created_by", StringType(), nullable=False),  # admin user id
    StructField("created_at", TimestampType(), nullable=False),
    StructField("status", StringType(), nullable=False),  # active/ended/cancelled
])

manual_events_raw_table_properties = {
    "format-version": "2",
    "write.format.default": "parquet",
    "write.parquet.compression-codec": "snappy",
}

manual_events_raw_partition_spec = ["date(start_time)", "event_type"]

manual_events_raw_description = """
Manual events created by administrators for trend detection.
Types: football matches, political events, local wilaya events.
Used to distinguish event-based trends from organic trends.
"""

# Valid event types
VALID_MANUAL_EVENT_TYPES = [
    "football",
    "politics",
    "local",
    "national",
    "cultural"
]

# Valid status values
VALID_EVENT_STATUS = [
    "active",
    "ended",
    "cancelled"
]

manual_events_raw_ddl = """
CREATE TABLE IF NOT EXISTS algblogs_catalog.raw.manual_events (
    event_id STRING NOT NULL,
    event_type STRING NOT NULL,
    title STRING NOT NULL,
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP,
    wilaya_id INT,
    keywords ARRAY<STRING> NOT NULL,
    priority INT NOT NULL,
    created_by STRING NOT NULL,
    created_at TIMESTAMP NOT NULL,
    status STRING NOT NULL
)
USING iceberg
PARTITIONED BY (days(start_time), event_type)
TBLPROPERTIES (
    'format-version' = '2',
    'write.format.default' = 'parquet',
    'write.parquet.compression-codec' = 'snappy'
)
LOCATION 's3://algblogs-lakehouse-prod/raw/manual_events/'
"""
