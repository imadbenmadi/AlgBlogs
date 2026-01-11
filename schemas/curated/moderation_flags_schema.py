"""
Curated moderation flags schema
"""
from pyspark.sql.types import (
    StructType, StructField, StringType, DoubleType, TimestampType
)

moderation_flags_schema = StructType([
    StructField("date", StringType(), nullable=False),
    StructField("content_type", StringType(), nullable=False),  # post|comment
    StructField("content_id", StringType(), nullable=False),
    StructField("toxicity_score", DoubleType(), nullable=False),
    StructField("hate_score", DoubleType(), nullable=False),
    StructField("violence_score", DoubleType(), nullable=False),
    StructField("max_score", DoubleType(), nullable=False),
    StructField("decision", StringType(), nullable=False),  # approved|flagged|blocked
    StructField("model_version", StringType(), nullable=False),
    StructField("created_at", TimestampType(), nullable=False),
])

moderation_flags_table_properties = {
    "format-version": "2",
    "write.format.default": "parquet",
}

moderation_flags_partition_spec = ["date", "decision"]

moderation_flags_ddl = """
CREATE TABLE IF NOT EXISTS `algblogs_catalog`.`curated`.`moderation_flags` (
    date STRING NOT NULL,
    content_type STRING NOT NULL,
    content_id STRING NOT NULL,
    toxicity_score DOUBLE NOT NULL,
    hate_score DOUBLE NOT NULL,
    violence_score DOUBLE NOT NULL,
    max_score DOUBLE NOT NULL,
    decision STRING NOT NULL,
    model_version STRING NOT NULL,
    created_at TIMESTAMP NOT NULL
)
USING iceberg
PARTITIONED BY (date, decision)
LOCATION 's3://algblogs-lakehouse-prod/curated/moderation/'
"""
