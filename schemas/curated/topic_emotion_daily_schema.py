"""
Curated topic emotion daily schema
"""
from pyspark.sql.types import (
    StructType, StructField, StringType, DoubleType, IntegerType, BooleanType
)

topic_emotion_daily_schema = StructType([
    StructField("date", StringType(), nullable=False),
    StructField("topic_id", StringType(), nullable=False),
    StructField("wilaya_id", IntegerType(), nullable=True),
    StructField("wilaya_name", StringType(), nullable=True),
    StructField("anger", DoubleType(), nullable=False),
    StructField("joy", DoubleType(), nullable=False),
    StructField("fear", DoubleType(), nullable=False),
    StructField("sadness", DoubleType(), nullable=False),
    StructField("neutral", DoubleType(), nullable=False),
    StructField("emotion_volatility", DoubleType(), nullable=False),
    StructField("narrative_shift_flag", BooleanType(), nullable=False),
    StructField("sample_size", IntegerType(), nullable=False),
])

topic_emotion_daily_table_properties = {
    "format-version": "2",
    "write.format.default": "parquet",
}

topic_emotion_daily_partition_spec = ["date"]

topic_emotion_daily_ddl = """
CREATE TABLE IF NOT EXISTS `algblogs_catalog`.`curated`.`topic_emotion_daily` (
    date STRING NOT NULL,
    topic_id STRING NOT NULL,
    wilaya_id INT,
    wilaya_name STRING,
    anger DOUBLE NOT NULL,
    joy DOUBLE NOT NULL,
    fear DOUBLE NOT NULL,
    sadness DOUBLE NOT NULL,
    neutral DOUBLE NOT NULL,
    emotion_volatility DOUBLE NOT NULL,
    narrative_shift_flag BOOLEAN NOT NULL,
    sample_size INT NOT NULL
)
USING iceberg
PARTITIONED BY (date)
LOCATION 's3://algblogs-lakehouse-prod/curated/emotion/'
"""
