"""
Staged comments clean schema definition
"""
try:
    from pyspark.sql.types import (
        StructType, StructField, StringType, TimestampType, IntegerType, DateType
    )
except Exception:  # pragma: no cover
    StructType = None  # type: ignore
    StructField = None  # type: ignore
    StringType = None  # type: ignore
    TimestampType = None  # type: ignore
    IntegerType = None  # type: ignore
    DateType = None  # type: ignore

# Column list (pure Python) so non-Spark services (API) can import this module.
COMMENTS_CLEAN_COLUMNS = [
    "comment_id",
    "post_id",
    "user_id",
    "created_at",
    "date",
    "wilaya_id",
    "wilaya_name",
    "body",
    "language",
    "content_length",
    "word_count",
    "processing_timestamp",
]

comments_clean_schema = None
if StructType is not None:
    comments_clean_schema = StructType([
        StructField("comment_id", StringType(), nullable=False),
        StructField("post_id", StringType(), nullable=False),
        StructField("user_id", StringType(), nullable=False),
        StructField("created_at", TimestampType(), nullable=False),
        StructField("date", DateType(), nullable=False),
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
}

comments_clean_partition_spec = ["date"]

comments_clean_description = """
Cleaned and standardized comments data.
Deduplication applied, timestamps normalized.
"""

comments_clean_ddl = """
CREATE TABLE IF NOT EXISTS `algblogs_catalog`.`staged`.`comments_clean` (
    comment_id STRING NOT NULL,
    post_id STRING NOT NULL,
    user_id STRING NOT NULL,
    created_at TIMESTAMP NOT NULL,
    date DATE NOT NULL,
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
    'format-version' = '2'
)
"""
