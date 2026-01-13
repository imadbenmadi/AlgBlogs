"""
Pipeline metadata tracking schema
"""
from pyspark.sql.types import (
    StructType, StructField, StringType, TimestampType, IntegerType, BooleanType
)

pipeline_runs_schema = StructType([
    StructField("run_id", StringType(), nullable=False),
    StructField("pipeline_name", StringType(), nullable=False),
    StructField("start_time", TimestampType(), nullable=False),
    StructField("end_time", TimestampType(), nullable=True),
    StructField("status", StringType(), nullable=False),  # running|success|failed
    StructField("rows_in", IntegerType(), nullable=True),
    StructField("rows_out", IntegerType(), nullable=True),
    StructField("dq_passed", BooleanType(), nullable=True),
    StructField("dq_report_path", StringType(), nullable=True),
    StructField("error_message", StringType(), nullable=True),
])

pipeline_runs_table_properties = {
    "format-version": "2",
    "write.format.default": "parquet",
}

pipeline_runs_partition_spec = ["date(start_time)"]

pipeline_runs_ddl = """
CREATE TABLE IF NOT EXISTS `algblogs_catalog`.`metadata`.`pipeline_runs` (
    run_id STRING NOT NULL,
    pipeline_name STRING NOT NULL,
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP,
    status STRING NOT NULL,
    rows_in INT,
    rows_out INT,
    dq_passed BOOLEAN,
    dq_report_path STRING,
    error_message STRING
)
USING iceberg
PARTITIONED BY (days(start_time))
LOCATION 's3://algblogs-lakehouse-prod/metadata/pipeline_runs/'
"""
