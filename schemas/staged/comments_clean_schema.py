"""
Staged comments clean schema definition
"""
from pyspark.sql.types import (
    StructType, StructField, StringType, TimestampType, IntegerType
)

comments_clean_schema = StructType([
    StructField("comment_id", StringType(), nullable=False),
    StructField("post_id", StringType(), nullable=False),
    StructField("user_id", StringType(), nullable=False),
    StructField("created_at", TimestampType(), nullable=False),
    StructField("date", StringType(), nullable=False),
    StructField("wilaya_id", IntegerType(), nullable=False),
    StructField("wilaya_name", StringType(), nullable=False),
    StructField("body", StringType(), nullable=False),
    StructField("language", StringType(), nullable=False),
    StructField("content_length", IntegerType(), nullable=False),
    StructField("word_count", IntegerType(), nullable=False),
    StructField("processing_timestamp", TimestampType(), nullable=False),
])

comments_clean_table_properties = {
    "format-version": "2",
    "write.format.default": "parquet",
    "write.parquet.compression-codec": "snappy",
}

comments_clean_partition_spec = ["date"]

comments_clean_description = """
Cleaned and standardized comments data.
Deduplication applied, timestamps normalized.
"""

comments_clean_ddl = """
CREATE TABLE IF NOT EXISTS algblogs_catalog.staged.comments_clean (
    comment_id STRING NOT NULL,
    post_id STRING NOT NULL,
    user_id STRING NOT NULL,
    created_at TIMESTAMP NOT NULL,
    date STRING NOT NULL,
    wilaya_id INT NOT NULL,
    wilaya_name STRING NOT NULL,
    body STRING NOT NULL,
    language STRING NOT NULL,
    content_length INT NOT NULL,
    word_count INT NOT NULL,
    processing_timestamp TIMESTAMP NOT NULL
)
USING iceberg
PARTITIONED BY (date)
TBLPROPERTIES (
    'format-version' = '2',
    'write.format.default' = 'parquet',
    'write.parquet.compression-codec' = 'snappy'
)
LOCATION 's3://algblogs-lakehouse-prod/staged/comments_clean/'
"""
