"""Initial schema.

Revision ID: 001
Revises:
Create Date: 2026-03-28
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Users
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("github_id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(255), nullable=False),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("avatar_url", sa.String(512), nullable=True),
        sa.Column("access_token", sa.String(512), nullable=True),
        sa.Column("is_active", sa.Boolean(), default=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
        sa.UniqueConstraint("github_id", name="uq_users_github_id"),
        sa.UniqueConstraint("username", name="uq_users_username"),
    )
    op.create_index("ix_users_github_id", "users", ["github_id"])

    # Rulesets
    op.create_table(
        "rulesets",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_default", sa.Boolean(), default=False),
        sa.Column("categories", sa.JSON(), nullable=True),
        sa.Column("rules", sa.JSON(), nullable=True),
        sa.Column("severity_threshold", sa.String(20), default="info"),
        sa.Column("max_comments_per_file", sa.Integer(), default=10),
        sa.Column("max_comments_per_review", sa.Integer(), default=50),
        sa.Column("custom_instructions", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_rulesets"),
        sa.UniqueConstraint("name", name="uq_rulesets_name"),
    )

    # Repositories
    op.create_table(
        "repositories",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("github_id", sa.Integer(), nullable=False),
        sa.Column("full_name", sa.String(512), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("default_branch", sa.String(255), default="main"),
        sa.Column("is_active", sa.Boolean(), default=True),
        sa.Column("auto_review", sa.Boolean(), default=True),
        sa.Column("language", sa.String(100), nullable=True),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("ruleset_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_repositories"),
        sa.UniqueConstraint("github_id", name="uq_repositories_github_id"),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], name="fk_repositories_owner_id_users"),
        sa.ForeignKeyConstraint(
            ["ruleset_id"], ["rulesets.id"], name="fk_repositories_ruleset_id_rulesets"
        ),
    )
    op.create_index("ix_repositories_full_name", "repositories", ["full_name"])

    # Reviews
    op.create_table(
        "reviews",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("pr_number", sa.Integer(), nullable=False),
        sa.Column("pr_title", sa.String(512), nullable=False),
        sa.Column("pr_url", sa.String(1024), nullable=False),
        sa.Column("head_sha", sa.String(40), nullable=False),
        sa.Column("base_branch", sa.String(255), nullable=False),
        sa.Column("head_branch", sa.String(255), nullable=False),
        sa.Column("status", sa.String(20), default="pending"),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("score", sa.Float(), nullable=True),
        sa.Column("files_reviewed", sa.Integer(), default=0),
        sa.Column("issues_found", sa.Integer(), default=0),
        sa.Column("llm_provider", sa.String(50), nullable=True),
        sa.Column("llm_model", sa.String(100), nullable=True),
        sa.Column("tokens_used", sa.Integer(), default=0),
        sa.Column("duration_seconds", sa.Float(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("repository_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_reviews"),
        sa.ForeignKeyConstraint(
            ["repository_id"], ["repositories.id"], name="fk_reviews_repository_id_repositories"
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_reviews_user_id_users"),
    )

    # PR Comments
    op.create_table(
        "pr_comments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("github_comment_id", sa.Integer(), nullable=True),
        sa.Column("file_path", sa.String(1024), nullable=False),
        sa.Column("line_number", sa.Integer(), nullable=True),
        sa.Column("side", sa.String(10), default="RIGHT"),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("severity", sa.String(20), default="info"),
        sa.Column("category", sa.String(30), default="best_practices"),
        sa.Column("suggestion", sa.Text(), nullable=True),
        sa.Column("is_posted", sa.Boolean(), default=False),
        sa.Column("review_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_pr_comments"),
        sa.ForeignKeyConstraint(
            ["review_id"], ["reviews.id"], name="fk_pr_comments_review_id_reviews"
        ),
    )


def downgrade() -> None:
    op.drop_table("pr_comments")
    op.drop_table("reviews")
    op.drop_table("repositories")
    op.drop_table("rulesets")
    op.drop_table("users")
