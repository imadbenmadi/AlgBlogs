"""Staged analytics events schema.

This table normalizes raw canonical events into a consistent, queryable shape.
"""

analytics_events_clean_ddl = """
CREATE TABLE IF NOT EXISTS `algblogs_catalog`.`staged`.`analytics_events_clean` (
    id STRING NOT NULL,
    event_name STRING NOT NULL,
    user_id STRING,
    session_id STRING,
    surface STRING,
    post_id STRING,
    comment_id STRING,
    topic_id STRING,
    position INT,
    ranking_reason STRING,
    experiment MAP<STRING, STRING>,
    properties MAP<STRING, STRING>,
    ip STRING,
    user_agent STRING,
    created_at TIMESTAMP NOT NULL,
    date DATE NOT NULL,
    source STRING,
    processing_timestamp TIMESTAMP NOT NULL
)
USING iceberg
PARTITIONED BY (date, event_name)
TBLPROPERTIES (
    'format-version' = '2',
    'write.format.default' = 'parquet'
)
"""
