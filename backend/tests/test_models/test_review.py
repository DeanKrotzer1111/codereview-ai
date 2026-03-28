"""Tests for the Review model."""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import PRComment, Repository, Review, ReviewStatus, User


@pytest.mark.asyncio
async def test_create_review(db_session: AsyncSession, sample_repository: Repository) -> None:
    review = Review(
        pr_number=1,
        pr_title="Initial PR",
        pr_url="https://github.com/test/repo/pull/1",
        head_sha="a" * 40,
        base_branch="main",
        head_branch="dev",
        repository_id=sample_repository.id,
    )
    db_session.add(review)
    await db_session.flush()

    assert review.id is not None
    assert review.status == ReviewStatus.PENDING
    assert review.files_reviewed == 0
    assert review.tokens_used == 0


@pytest.mark.asyncio
async def test_review_repr(sample_review: Review) -> None:
    r = repr(sample_review)
    assert "42" in r
    assert "completed" in r


@pytest.mark.asyncio
async def test_review_comments_relationship(
    sample_review: Review, sample_comments: list[PRComment]
) -> None:
    assert len(sample_review.comments) == 2


@pytest.mark.asyncio
async def test_review_repository_relationship(sample_review: Review) -> None:
    assert sample_review.repository is not None
    assert sample_review.repository.full_name == "testuser/test-repo"
