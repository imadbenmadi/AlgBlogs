"""
Staged engagement events clean schema definition
"""
try:
    from pyspark.sql.types import (
        StructType, StructField, StringType, TimestampType, IntegerType, MapType, DateType
    )
except Exception:  # pragma: no cover
    StructType = None  # type: ignore
    StructField = None  # type: ignore
    StringType = None  # type: ignore
    TimestampType = None  # type: ignore
    IntegerType = None  # type: ignore
    MapType = None  # type: ignore
    DateType = None  # type: ignore

# Column list (pure Python) so non-Spark services (API) can import this module.
ENGAGEMENT_CLEAN_COLUMNS = [
    "event_id",
    "event_type",
    "post_id",
    "user_id",
    "created_at",
    "date",
    "wilaya_id",
    "wilaya_name",
    "metadata",
    "processing_timestamp",
]

engagement_clean_schema = None
if StructType is not None:
    engagement_clean_schema = StructType([
        StructField("event_id", StringType(), nullable=False),
        StructField("event_type", StringType(), nullable=False),
        StructField("post_id", StringType(), nullable=False),
        StructField("user_id", StringType(), nullable=False),
        StructField("created_at", TimestampType(), nullable=False),
        StructField("date", DateType(), nullable=False),
        StructField("wilaya_id", IntegerType(), nullable=False),
        StructField("wilaya_name", StringType(), nullable=False),
        StructField("metadata", MapType(StringType(), StringType()), nullable=True),
        StructField("processing_timestamp", TimestampType(), nullable=False),
    ])

engagement_clean_table_properties = {
    "format-version": "2",
}

engagement_clean_partition_spec = ["date", "event_type"]

engagement_clean_description = """
Cleaned engagement events with validated event types.
Metadata parsed from JSON to map structure.
"""

engagement_clean_ddl = """
CREATE TABLE IF NOT EXISTS `algblogs_catalog`.`staged`.`engagement_clean` (
    event_id STRING NOT NULL,
    event_type STRING NOT NULL,
    post_id STRING NOT NULL,
    user_id STRING NOT NULL,
    created_at TIMESTAMP NOT NULL,
    date DATE NOT NULL,
    wilaya_id INT NOT NULL,
    wilaya_name STRING NOT NULL,
    metadata MAP<STRING, STRING>,
    processing_timestamp TIMESTAMP NOT NULL
)
USING iceberg
PARTITIONED BY (date, event_type)
TBLPROPERTIES (
    'format-version' = '2'
)
"""
