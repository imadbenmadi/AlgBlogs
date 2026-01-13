"""Pydantic request/response models for the FastAPI service.

These models define the API contract (validation + OpenAPI). They are intentionally
separate from the Spark/Databricks schemas in `schemas/`, which represent storage
schemas for tables and pipelines.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    username: str
    password: str
    wilaya_id: int = Field(ge=1, le=58)
    birth_year: Optional[int] = Field(default=None, ge=1900, le=2100)
    show_sensitive_content: bool = False


class UserLogin(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    password: str


class UpdateMeRequest(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    username: Optional[str] = Field(default=None, min_length=1, max_length=50)
    wilaya_id: Optional[int] = Field(default=None, ge=1, le=58)
    birth_year: Optional[int] = Field(default=None, ge=1900, le=2100)
    show_sensitive_content: Optional[bool] = None


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=6, max_length=200)


class User(BaseModel):
    id: str
    email: Optional[str] = None
    phone: Optional[str] = None
    username: str
    wilaya_id: int
    created_at: datetime
    birth_year: Optional[int] = None
    show_sensitive_content: bool = False


class AuthResponse(BaseModel):
    user: User
    token: str


class SeedConfig(BaseModel):
    users: int = Field(default=100, ge=1, le=10000)
    posts_per_user: int = Field(default=5, ge=1, le=50)
    comments_per_post: int = Field(default=3, ge=0, le=20)
    engagement_multiplier: float = Field(default=2.0, ge=0.5, le=10.0)


class SeedResponse(BaseModel):
    success: bool
    message: str
    stats: Dict[str, int]
    s3_paths: List[str]


class PostAuthor(BaseModel):
    username: str
    avatar_url: Optional[str] = None


class PostMetrics(BaseModel):
    views: int = 0
    upvotes: int = 0
    comments: int = 0


class PostModel(BaseModel):
    post_id: str
    user_id: str
    title: str
    body: str
    created_at: str
    wilaya_id: int
    topic_id: str
    language: str
    author: Optional[PostAuthor] = None
    metrics: Optional[PostMetrics] = None
    trend_score: Optional[float] = None
    emotion_scores: Optional[Dict[str, float]] = None
    moderation_decision: Optional[str] = None
    is_sensitive: Optional[bool] = None
    should_blur: Optional[bool] = None
    sensitive_label: Optional[str] = None
    is_locked: Optional[bool] = None
    is_saved: Optional[bool] = None


class FeedPostModel(PostModel):
    feed_score: float
    reason_codes: List[str]
    ranking_reason: Optional[str] = None
    score_components: Optional[Dict[str, float]] = None
    ranker_variant: Optional[str] = None
    is_exploration: Optional[bool] = None


class CommentModel(BaseModel):
    comment_id: str
    post_id: str
    user_id: str
    parent_comment_id: Optional[str] = None
    body: str
    created_at: str
    author: Optional[PostAuthor] = None
    upvotes: int = 0


class PaginatedFeedResponse(BaseModel):
    items: List[FeedPostModel]
    total: int
    page: int
    page_size: int
    has_more: bool


class CreatePostRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=10000)
    topic_id: str = Field(min_length=1, max_length=100)
    language: str = Field(default="en", min_length=2, max_length=5)


class CreateCommentRequest(BaseModel):
    body: str = Field(min_length=1, max_length=2000)
    parent_comment_id: Optional[str] = None


class ReportRequest(BaseModel):
    post_id: str
    reason: str = Field(min_length=1, max_length=200)


class ManualEventCreate(BaseModel):
    event_type: str
    title: str
    start_time: datetime
    end_time: datetime
    wilaya_id: Optional[int] = Field(default=None, ge=1, le=58)
    keywords: List[str] = Field(default_factory=list)
    priority: int = Field(default=3, ge=1, le=10)


class ManualEvent(ManualEventCreate):
    event_id: str
    created_at: datetime


class FeaturedPostRequest(BaseModel):
    post_id: str = Field(min_length=1, max_length=200)


class FeaturedPostItem(BaseModel):
    post_id: str
    featured_at: str
    featured_by: Optional[str] = None
    title: Optional[str] = None
    topic_id: Optional[str] = None
    wilaya_id: Optional[int] = None
    created_at: Optional[str] = None


class AdminLoginRequest(BaseModel):
    email: str
    password: str


class AdminLoginHistoryItem(BaseModel):
    id: str
    admin_email: str
    ip: Optional[str] = None
    user_agent: Optional[str] = None
    success: bool
    created_at: datetime


class AdminLoginAnalysis(BaseModel):
    total_attempts: int
    successful_attempts: int
    failed_attempts: int
    last_success_at: Optional[datetime] = None


class AdminUserSummary(BaseModel):
    id: str
    email: Optional[str] = None
    phone: Optional[str] = None
    username: str
    wilaya_id: int
    created_at: datetime
    is_banned: Optional[bool] = None
    banned_until: Optional[datetime] = None
    ban_reason: Optional[str] = None


class BanUserRequest(BaseModel):
    reason: Optional[str] = Field(default=None, min_length=0, max_length=200)
    banned_until: Optional[datetime] = None


class AutomodRule(BaseModel):
    id: str
    pattern: str
    applies_to: str = Field(default="posts", description="posts|comments")
    action: str = Field(default="flag", description="flag|block")
    enabled: bool = True
    created_at: datetime
    created_by: Optional[str] = None


class AutomodRuleCreate(BaseModel):
    pattern: str = Field(min_length=1, max_length=200)
    applies_to: str = Field(default="posts", min_length=4, max_length=20)
    action: str = Field(default="flag", min_length=4, max_length=20)
    enabled: bool = True


class DQRunItem(BaseModel):
    key: str
    run_time: Optional[str] = None
    dataset: Optional[str] = None
    passed: Optional[bool] = None
    report_uri: Optional[str] = None


class AnalyticsEventIn(BaseModel):
    event_name: str = Field(min_length=1, max_length=80)
    surface: Optional[str] = Field(default=None, min_length=1, max_length=80)
    post_id: Optional[str] = Field(default=None, max_length=200)
    comment_id: Optional[str] = Field(default=None, max_length=200)
    topic_id: Optional[str] = Field(default=None, max_length=100)
    position: Optional[int] = Field(default=None, ge=0, le=10000)
    ranking_reason: Optional[str] = Field(default=None, max_length=200)
    experiment: Optional[Dict[str, str]] = None
    properties: Optional[Dict[str, Any]] = None


class AnalyticsEventOut(BaseModel):
    id: str
    created_at: datetime


class AnalyticsOverview(BaseModel):
    window_hours: int
    total_events: int
    active_users: int
    events_by_name: Dict[str, int]


class AdminUserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    username: Optional[str] = None
    wilaya_id: Optional[int] = Field(default=None, ge=1, le=58)
    password: Optional[str] = Field(default=None, min_length=4, max_length=200)


class AdminPostSummary(BaseModel):
    post_id: str
    user_id: str
    title: str
    created_at: str
    wilaya_id: int
    topic_id: str
    language: str
    moderation_status: str = "active"


class AdminPostUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    body: Optional[str] = Field(default=None, min_length=1, max_length=10000)
    topic_id: Optional[str] = Field(default=None, min_length=1, max_length=100)
    language: Optional[str] = Field(default=None, min_length=2, max_length=5)
    moderation_status: Optional[str] = Field(default=None, min_length=1, max_length=20)


class ModerationReportItem(BaseModel):
    post_id: str
    reports: int
    last_reason: Optional[str] = None
    last_reported_at: Optional[str] = None
    post_title: Optional[str] = None
    moderation_status: str = "active"
