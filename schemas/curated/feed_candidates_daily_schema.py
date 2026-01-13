"""
Curated feed candidates daily schema
"""
try:
    from pyspark.sql.types import (
        StructType, StructField, StringType, DoubleType, ArrayType, IntegerType
    )
except Exception:  # pragma: no cover
    StructType = None  # type: ignore
    StructField = None  # type: ignore
    StringType = None  # type: ignore
    DoubleType = None  # type: ignore
    ArrayType = None  # type: ignore
    IntegerType = None  # type: ignore

# Column list (pure Python) so non-Spark services (API) can import this module.
FEED_CANDIDATES_DAILY_COLUMNS = [
    "date",
    "segment_id",
    "post_id",
    "base_score",
    "trend_score",
    "geo_weight",
    "emotion_balance",
    "freshness_score",
    "safety_score",
    "rank",
    "reason_codes",
]

feed_candidates_daily_schema = None
if StructType is not None:
    feed_candidates_daily_schema = StructType([
        StructField("date", StringType(), nullable=False),
        StructField("segment_id", StringType(), nullable=False),  # wilaya_id:interest_cluster
        StructField("post_id", StringType(), nullable=False),
        StructField("base_score", DoubleType(), nullable=False),
        StructField("trend_score", DoubleType(), nullable=False),
        StructField("geo_weight", DoubleType(), nullable=False),
        StructField("emotion_balance", DoubleType(), nullable=False),
        StructField("freshness_score", DoubleType(), nullable=False),
        StructField("safety_score", DoubleType(), nullable=False),
        StructField("rank", IntegerType(), nullable=False),
        StructField("reason_codes", ArrayType(StringType()), nullable=False),
    ])

feed_candidates_daily_table_properties = {
    "format-version": "2",
    "write.format.default": "parquet",
}

feed_candidates_daily_partition_spec = ["date"]

feed_candidates_daily_ddl = """
CREATE TABLE IF NOT EXISTS `algblogs_catalog`.`curated`.`feed_candidates_daily` (
    date STRING NOT NULL,
    segment_id STRING NOT NULL,
    post_id STRING NOT NULL,
    base_score DOUBLE NOT NULL,
    trend_score DOUBLE NOT NULL,
    geo_weight DOUBLE NOT NULL,
    emotion_balance DOUBLE NOT NULL,
    freshness_score DOUBLE NOT NULL,
    safety_score DOUBLE NOT NULL,
    rank INT NOT NULL,
    reason_codes ARRAY<STRING> NOT NULL
)
USING iceberg
PARTITIONED BY (date)
LOCATION 's3://algblogs-lakehouse-prod/curated/feed/'
"""
