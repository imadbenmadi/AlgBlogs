"""
Curated topic trends daily schema
"""
from pyspark.sql.types import (
    StructType, StructField, StringType, DoubleType, IntegerType
)

topic_trends_daily_schema = StructType([
    StructField("date", StringType(), nullable=False),
    StructField("topic_id", StringType(), nullable=False),
    StructField("wilaya_id", IntegerType(), nullable=True),  # null for national
    StructField("wilaya_name", StringType(), nullable=True),
    StructField("trend_score", DoubleType(), nullable=False),
    StructField("trend_type", StringType(), nullable=False),  # event|organic
    StructField("event_id", StringType(), nullable=True),  # null for organic
    StructField("post_count", IntegerType(), nullable=False),
    StructField("engagement_count", IntegerType(), nullable=False),
    StructField("unique_users", IntegerType(), nullable=False),
    StructField("reasons_json", StringType(), nullable=True),
])

topic_trends_daily_table_properties = {
    "format-version": "2",
    "write.format.default": "parquet",
}

topic_trends_daily_partition_spec = ["date"]

topic_trends_daily_ddl = """
CREATE TABLE IF NOT EXISTS `algblogs_catalog`.`curated`.`topic_trends_daily` (
    date STRING NOT NULL,
    topic_id STRING NOT NULL,
    wilaya_id INT,
    wilaya_name STRING,
    trend_score DOUBLE NOT NULL,
    trend_type STRING NOT NULL,
    event_id STRING,
    post_count INT NOT NULL,
    engagement_count INT NOT NULL,
    unique_users INT NOT NULL,
    reasons_json STRING
)
USING iceberg
PARTITIONED BY (date)
LOCATION 's3://algblogs-lakehouse-prod/curated/trends/'
"""
