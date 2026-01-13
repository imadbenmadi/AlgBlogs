"""Curated analytics marts (facts) derived from staged analytics events.

These are query-ready fact tables used by dashboards, ML training, and monitoring.
"""

fact_impressions_ddl = """
CREATE TABLE IF NOT EXISTS `algblogs_catalog`.`curated`.`fact_impressions` (
    event_id STRING NOT NULL,
    user_id STRING,
    session_id STRING,
    post_id STRING,
    topic_id STRING,
    surface STRING,
    position INT,
    ranking_reason STRING,
    created_at TIMESTAMP NOT NULL,
    date DATE NOT NULL,
    experiment MAP<STRING, STRING>,
    properties MAP<STRING, STRING>,
    processing_timestamp TIMESTAMP NOT NULL
)
USING iceberg
PARTITIONED BY (date)
TBLPROPERTIES ('format-version' = '2', 'write.format.default' = 'parquet')
"""

fact_clicks_ddl = """
CREATE TABLE IF NOT EXISTS `algblogs_catalog`.`curated`.`fact_clicks` (
    event_id STRING NOT NULL,
    user_id STRING,
    session_id STRING,
    post_id STRING,
    topic_id STRING,
    surface STRING,
    position INT,
    ranking_reason STRING,
    created_at TIMESTAMP NOT NULL,
    date DATE NOT NULL,
    experiment MAP<STRING, STRING>,
    properties MAP<STRING, STRING>,
    processing_timestamp TIMESTAMP NOT NULL
)
USING iceberg
PARTITIONED BY (date)
TBLPROPERTIES ('format-version' = '2', 'write.format.default' = 'parquet')
"""

fact_dwell_ddl = """
CREATE TABLE IF NOT EXISTS `algblogs_catalog`.`curated`.`fact_dwell` (
    event_id STRING NOT NULL,
    user_id STRING,
    session_id STRING,
    post_id STRING,
    surface STRING,
    created_at TIMESTAMP NOT NULL,
    date DATE NOT NULL,
    dwell_ms BIGINT,
    max_scroll_depth_pct INT,
    experiment MAP<STRING, STRING>,
    properties MAP<STRING, STRING>,
    processing_timestamp TIMESTAMP NOT NULL
)
USING iceberg
PARTITIONED BY (date)
TBLPROPERTIES ('format-version' = '2', 'write.format.default' = 'parquet')
"""

fact_saves_ddl = """
CREATE TABLE IF NOT EXISTS `algblogs_catalog`.`curated`.`fact_saves` (
    event_id STRING NOT NULL,
    user_id STRING,
    session_id STRING,
    post_id STRING,
    surface STRING,
    created_at TIMESTAMP NOT NULL,
    date DATE NOT NULL,
    action STRING NOT NULL,
    experiment MAP<STRING, STRING>,
    properties MAP<STRING, STRING>,
    processing_timestamp TIMESTAMP NOT NULL
)
USING iceberg
PARTITIONED BY (date)
TBLPROPERTIES ('format-version' = '2', 'write.format.default' = 'parquet')
"""

fact_follows_ddl = """
CREATE TABLE IF NOT EXISTS `algblogs_catalog`.`curated`.`fact_follows` (
    event_id STRING NOT NULL,
    user_id STRING,
    session_id STRING,
    topic_id STRING,
    surface STRING,
    created_at TIMESTAMP NOT NULL,
    date DATE NOT NULL,
    action STRING NOT NULL,
    experiment MAP<STRING, STRING>,
    properties MAP<STRING, STRING>,
    processing_timestamp TIMESTAMP NOT NULL
)
USING iceberg
PARTITIONED BY (date)
TBLPROPERTIES ('format-version' = '2', 'write.format.default' = 'parquet')
"""

fact_moderation_actions_ddl = """
CREATE TABLE IF NOT EXISTS `algblogs_catalog`.`curated`.`fact_moderation_actions` (
    event_id STRING NOT NULL,
    event_name STRING NOT NULL,
    actor_admin_email STRING,
    target_user_id STRING,
    post_id STRING,
    created_at TIMESTAMP NOT NULL,
    date DATE NOT NULL,
    properties MAP<STRING, STRING>,
    processing_timestamp TIMESTAMP NOT NULL
)
USING iceberg
PARTITIONED BY (date, event_name)
TBLPROPERTIES ('format-version' = '2', 'write.format.default' = 'parquet')
"""
