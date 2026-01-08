"""
Curated schemas package
"""

from .topic_trends_daily_schema import (
    topic_trends_daily_schema,
    topic_trends_daily_table_properties,
    topic_trends_daily_partition_spec,
    topic_trends_daily_ddl
)

from .topic_emotion_daily_schema import (
    topic_emotion_daily_schema,
    topic_emotion_daily_table_properties,
    topic_emotion_daily_partition_spec,
    topic_emotion_daily_ddl
)

from .feed_candidates_daily_schema import (
    feed_candidates_daily_schema,
    feed_candidates_daily_table_properties,
    feed_candidates_daily_partition_spec,
    feed_candidates_daily_ddl
)

from .moderation_flags_schema import (
    moderation_flags_schema,
    moderation_flags_table_properties,
    moderation_flags_partition_spec,
    moderation_flags_ddl
)

from .community_health_daily_schema import (
    community_health_daily_schema,
    community_health_daily_table_properties,
    community_health_daily_partition_spec,
    community_health_daily_ddl
)

from .pipeline_runs_schema import (
    pipeline_runs_schema,
    pipeline_runs_table_properties,
    pipeline_runs_partition_spec,
    pipeline_runs_ddl
)

__all__ = [
    # Topic Trends
    'topic_trends_daily_schema',
    'topic_trends_daily_table_properties',
    'topic_trends_daily_partition_spec',
    'topic_trends_daily_ddl',
    # Topic Emotion
    'topic_emotion_daily_schema',
    'topic_emotion_daily_table_properties',
    'topic_emotion_daily_partition_spec',
    'topic_emotion_daily_ddl',
    # Feed Candidates
    'feed_candidates_daily_schema',
    'feed_candidates_daily_table_properties',
    'feed_candidates_daily_partition_spec',
    'feed_candidates_daily_ddl',
    # Moderation Flags
    'moderation_flags_schema',
    'moderation_flags_table_properties',
    'moderation_flags_partition_spec',
    'moderation_flags_ddl',
    # Community Health
    'community_health_daily_schema',
    'community_health_daily_table_properties',
    'community_health_daily_partition_spec',
    'community_health_daily_ddl',
    # Pipeline Runs
    'pipeline_runs_schema',
    'pipeline_runs_table_properties',
    'pipeline_runs_partition_spec',
    'pipeline_runs_ddl',
]
