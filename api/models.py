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


class UserLogin(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    password: str


class UpdateMeRequest(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    username: Optional[str] = Field(default=None, min_length=1, max_length=50)
    wilaya_id: Optional[int] = Field(default=None, ge=1, le=58)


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


class FeedPostModel(PostModel):
    feed_score: float
    reason_codes: List[str]


class CommentModel(BaseModel):
    comment_id: str
    post_id: str
    user_id: str
    body: str
    created_at: str
    author: Optional[PostAuthor] = None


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
