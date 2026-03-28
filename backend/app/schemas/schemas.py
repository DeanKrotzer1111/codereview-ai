"""Pydantic schemas for request/response validation."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------

class TimestampMixin(BaseModel):
    created_at: datetime
    updated_at: datetime | None = None


# ---------------------------------------------------------------------------
# User
# ---------------------------------------------------------------------------

class UserBase(BaseModel):
    username: str
    email: str | None = None
    avatar_url: str | None = None


class UserResponse(UserBase, TimestampMixin):
    model_config = ConfigDict(from_attributes=True)
    id: int
    github_id: int
    is_active: bool


class UserLogin(BaseModel):
    code: str = Field(..., description="GitHub OAuth code")


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ---------------------------------------------------------------------------
# Repository
# ---------------------------------------------------------------------------

class RepositoryBase(BaseModel):
    full_name: str
    name: str
    description: str | None = None
    language: str | None = None


class RepositoryCreate(RepositoryBase):
    github_id: int
    default_branch: str = "main"
    auto_review: bool = True
    ruleset_id: int | None = None


class RepositoryUpdate(BaseModel):
    auto_review: bool | None = None
    ruleset_id: int | None = None
    is_active: bool | None = None


class RepositoryResponse(RepositoryBase, TimestampMixin):
    model_config = ConfigDict(from_attributes=True)
    id: int
    github_id: int
    default_branch: str
    is_active: bool
    auto_review: bool
    owner_id: int
    ruleset_id: int | None = None


# ---------------------------------------------------------------------------
# Review
# ---------------------------------------------------------------------------

class ReviewBase(BaseModel):
    pr_number: int
    pr_title: str
    pr_url: str


class ReviewCreate(ReviewBase):
    head_sha: str
    base_branch: str
    head_branch: str
    repository_id: int


class ReviewResponse(ReviewBase, BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    head_sha: str
    base_branch: str
    head_branch: str
    status: str
    summary: str | None = None
    score: float | None = None
    files_reviewed: int
    issues_found: int
    llm_provider: str | None = None
    llm_model: str | None = None
    tokens_used: int
    duration_seconds: float | None = None
    repository_id: int
    user_id: int | None = None
    created_at: datetime
    completed_at: datetime | None = None
    comments: list[PRCommentResponse] = []


class ReviewListResponse(BaseModel):
    items: list[ReviewResponse]
    total: int
    page: int
    page_size: int


# ---------------------------------------------------------------------------
# PR Comment
# ---------------------------------------------------------------------------

class PRCommentBase(BaseModel):
    file_path: str
    line_number: int | None = None
    body: str
    severity: str = "info"
    category: str = "best_practices"


class PRCommentCreate(PRCommentBase):
    review_id: int
    suggestion: str | None = None


class PRCommentResponse(PRCommentBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    github_comment_id: int | None = None
    side: str
    suggestion: str | None = None
    is_posted: bool
    review_id: int
    created_at: datetime


# ---------------------------------------------------------------------------
# RuleSet
# ---------------------------------------------------------------------------

class RuleSetBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    categories: list[str] = Field(
        default=["security", "performance", "style", "bugs", "best_practices"]
    )
    severity_threshold: str = "info"
    max_comments_per_file: int = Field(default=10, ge=1, le=50)
    max_comments_per_review: int = Field(default=50, ge=1, le=200)
    custom_instructions: str | None = None


class RuleSetCreate(RuleSetBase):
    rules: dict[str, Any] = Field(default_factory=dict)
    is_default: bool = False


class RuleSetUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    categories: list[str] | None = None
    rules: dict[str, Any] | None = None
    severity_threshold: str | None = None
    max_comments_per_file: int | None = None
    max_comments_per_review: int | None = None
    custom_instructions: str | None = None


class RuleSetResponse(RuleSetBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    rules: dict[str, Any]
    is_default: bool
    created_at: datetime
    updated_at: datetime | None = None


# ---------------------------------------------------------------------------
# Analytics
# ---------------------------------------------------------------------------

class AnalyticsSummary(BaseModel):
    total_reviews: int
    total_comments: int
    total_repositories: int
    average_score: float | None
    average_issues_per_review: float
    reviews_by_status: dict[str, int]
    reviews_by_day: list[dict[str, Any]]
    top_categories: list[dict[str, Any]]
    top_severity: list[dict[str, Any]]


# ---------------------------------------------------------------------------
# Webhook
# ---------------------------------------------------------------------------

class WebhookPayload(BaseModel):
    """Minimal shape of a GitHub webhook event."""

    action: str
    number: int | None = None
    pull_request: dict[str, Any] | None = None
    repository: dict[str, Any] | None = None
    sender: dict[str, Any] | None = None
    installation: dict[str, Any] | None = None


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

class HealthResponse(BaseModel):
    status: str = "ok"
    version: str
    environment: str
