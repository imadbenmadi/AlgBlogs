"""
Staged manual events clean schema definition
"""
from pyspark.sql.types import (
    StructType, StructField, StringType, TimestampType,
    IntegerType, ArrayType
)

manual_events_clean_schema = StructType([
    StructField("event_id", StringType(), nullable=False),
    StructField("event_type", StringType(), nullable=False),
    StructField("title", StringType(), nullable=False),
    StructField("start_time", TimestampType(), nullable=False),
    StructField("end_time", TimestampType(), nullable=True),
    StructField("date", StringType(), nullable=False),
    StructField("wilaya_id", IntegerType(), nullable=True),
    StructField("wilaya_name", StringType(), nullable=True),
    StructField("keywords", ArrayType(StringType()), nullable=False),
    StructField("priority", IntegerType(), nullable=False),
    StructField("created_by", StringType(), nullable=False),
    StructField("created_at", TimestampType(), nullable=False),
    StructField("status", StringType(), nullable=False),
    StructField("processing_timestamp", TimestampType(), nullable=False),
])

manual_events_clean_table_properties = {
    "format-version": "2",
    "write.format.default": "parquet",
    "write.parquet.compression-codec": "snappy",
}

manual_events_clean_partition_spec = ["date", "event_type"]

manual_events_clean_description = """
Cleaned manual events with validated fields.
National events have null wilaya_id/wilaya_name.
"""

manual_events_clean_ddl = """
CREATE TABLE IF NOT EXISTS algblogs_catalog.staged.manual_events_clean (
    event_id STRING NOT NULL,
    event_type STRING NOT NULL,
    title STRING NOT NULL,
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP,
    date STRING NOT NULL,
    wilaya_id INT,
    wilaya_name STRING,
    keywords ARRAY<STRING> NOT NULL,
    priority INT NOT NULL,
    created_by STRING NOT NULL,
    created_at TIMESTAMP NOT NULL,
    status STRING NOT NULL,
    processing_timestamp TIMESTAMP NOT NULL
)
USING iceberg
PARTITIONED BY (date, event_type)
TBLPROPERTIES (
    'format-version' = '2',
    'write.format.default' = 'parquet',
    'write.parquet.compression-codec' = 'snappy'
)
LOCATION 's3://algblogs-lakehouse-prod/staged/manual_events_clean/'
"""
