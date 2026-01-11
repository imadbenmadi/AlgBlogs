"""Enriched comments schema (staged comments + emotion scores)."""

from pyspark.sql.types import (
    StructType,
    StructField,
    StringType,
    TimestampType,
    IntegerType,
    DoubleType,
)

comments_enriched_schema = StructType(
    [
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
        StructField("anger", DoubleType(), nullable=True),
        StructField("joy", DoubleType(), nullable=True),
        StructField("fear", DoubleType(), nullable=True),
        StructField("sadness", DoubleType(), nullable=True),
        StructField("neutral", DoubleType(), nullable=True),
        StructField("processing_timestamp", TimestampType(), nullable=False),
    ]
)

comments_enriched_ddl = """
CREATE TABLE IF NOT EXISTS `algblogs_catalog`.`enriched`.`comments_enriched` (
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
    anger DOUBLE,
    joy DOUBLE,
    fear DOUBLE,
    sadness DOUBLE,
    neutral DOUBLE,
    processing_timestamp TIMESTAMP NOT NULL
)
USING iceberg
PARTITIONED BY (date)
LOCATION 's3://algblogs-lakehouse-prod/enriched/comments_enriched/'
"""
