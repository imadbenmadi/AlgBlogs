"""
Raw schemas package for AlgBlogs platform
"""

from .posts_raw_schema import (
    posts_raw_schema,
    posts_raw_table_properties,
    posts_raw_partition_spec,
    posts_raw_ddl,
    posts_raw_description
)

from .comments_raw_schema import (
    comments_raw_schema,
    comments_raw_table_properties,
    comments_raw_partition_spec,
    comments_raw_ddl,
    comments_raw_description
)

from .engagement_events_raw_schema import (
    engagement_events_raw_schema,
    engagement_events_raw_table_properties,
    engagement_events_raw_partition_spec,
    engagement_events_raw_ddl,
    engagement_events_raw_description,
    VALID_EVENT_TYPES
)

from .manual_events_raw_schema import (
    manual_events_raw_schema,
    manual_events_raw_table_properties,
    manual_events_raw_partition_spec,
    manual_events_raw_ddl,
    manual_events_raw_description,
    VALID_MANUAL_EVENT_TYPES,
    VALID_EVENT_STATUS
)

__all__ = [
    # Posts
    'posts_raw_schema',
    'posts_raw_table_properties',
    'posts_raw_partition_spec',
    'posts_raw_ddl',
    'posts_raw_description',
    # Comments
    'comments_raw_schema',
    'comments_raw_table_properties',
    'comments_raw_partition_spec',
    'comments_raw_ddl',
    'comments_raw_description',
    # Engagement Events
    'engagement_events_raw_schema',
    'engagement_events_raw_table_properties',
    'engagement_events_raw_partition_spec',
    'engagement_events_raw_ddl',
    'engagement_events_raw_description',
    'VALID_EVENT_TYPES',
    # Manual Events
    'manual_events_raw_schema',
    'manual_events_raw_table_properties',
    'manual_events_raw_partition_spec',
    'manual_events_raw_ddl',
    'manual_events_raw_description',
    'VALID_MANUAL_EVENT_TYPES',
    'VALID_EVENT_STATUS',
]
