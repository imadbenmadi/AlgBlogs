"""
Curated community health daily schema
"""
from pyspark.sql.types import (
    StructType, StructField, StringType, DoubleType, IntegerType
)

community_health_daily_schema = StructType([
    StructField("date", StringType(), nullable=False),
    StructField("wilaya_id", IntegerType(), nullable=True),  # null for national
    StructField("wilaya_name", StringType(), nullable=True),
    StructField("toxicity_rate", DoubleType(), nullable=False),
    StructField("polarization_score", DoubleType(), nullable=False),
    StructField("emotion_variance", DoubleType(), nullable=False),
    StructField("avg_engagement_per_post", DoubleType(), nullable=False),
    StructField("active_users", IntegerType(), nullable=False),
    StructField("total_posts", IntegerType(), nullable=False),
    StructField("total_comments", IntegerType(), nullable=False),
    StructField("flagged_content_count", IntegerType(), nullable=False),
    StructField("alerts_json", StringType(), nullable=True),
])

community_health_daily_table_properties = {
    "format-version": "2",
    "write.format.default": "parquet",
}

community_health_daily_partition_spec = ["date"]

community_health_daily_ddl = """
CREATE TABLE IF NOT EXISTS `algblogs_catalog`.`curated`.`community_health_daily` (
    date STRING NOT NULL,
    wilaya_id INT,
    wilaya_name STRING,
    toxicity_rate DOUBLE NOT NULL,
    polarization_score DOUBLE NOT NULL,
    emotion_variance DOUBLE NOT NULL,
    avg_engagement_per_post DOUBLE NOT NULL,
    active_users INT NOT NULL,
    total_posts INT NOT NULL,
    total_comments INT NOT NULL,
    flagged_content_count INT NOT NULL,
    alerts_json STRING
)
USING iceberg
PARTITIONED BY (date)
LOCATION 's3://algblogs-lakehouse-prod/curated/community_health/'
"""
