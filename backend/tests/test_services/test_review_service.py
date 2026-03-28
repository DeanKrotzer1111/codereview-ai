"""Tests for the review service."""

from __future__ import annotations

import pytest
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import PRComment, Repository, Review, ReviewStatus
from app.services.review_service import get_analytics, get_review_by_id, get_reviews


@pytest.mark.asyncio
async def test_get_reviews_empty(db_session: AsyncSession) -> None:
    reviews, total = await get_reviews(db_session)
    assert reviews == []
    assert total == 0


@pytest.mark.asyncio
async def test_get_reviews_with_data(
    db_session: AsyncSession, sample_review: Review
) -> None:
    reviews, total = await get_reviews(db_session)
    assert total == 1
    assert reviews[0].id == sample_review.id


@pytest.mark.asyncio
async def test_get_reviews_filter_by_repository(
    db_session: AsyncSession, sample_review: Review, sample_repository: Repository
) -> None:
    reviews, total = await get_reviews(db_session, repository_id=sample_repository.id)
    assert total == 1

    reviews, total = await get_reviews(db_session, repository_id=99999)
    assert total == 0


@pytest.mark.asyncio
async def test_get_reviews_filter_by_status(
    db_session: AsyncSession, sample_review: Review
) -> None:
    reviews, total = await get_reviews(db_session, status="completed")
    assert total == 1

    reviews, total = await get_reviews(db_session, status="failed")
    assert total == 0


@pytest.mark.asyncio
async def test_get_reviews_pagination(
    db_session: AsyncSession, sample_review: Review
) -> None:
    reviews, total = await get_reviews(db_session, page=1, page_size=1)
    assert len(reviews) == 1

    reviews, total = await get_reviews(db_session, page=2, page_size=1)
    assert len(reviews) == 0


@pytest.mark.asyncio
async def test_get_review_by_id_found(
    db_session: AsyncSession, sample_review: Review
) -> None:
    review = await get_review_by_id(db_session, sample_review.id)
    assert review is not None
    assert review.pr_number == 42


@pytest.mark.asyncio
async def test_get_review_by_id_not_found(db_session: AsyncSession) -> None:
    review = await get_review_by_id(db_session, 99999)
    assert review is None


@pytest.mark.asyncio
async def test_get_analytics_empty(db_session: AsyncSession) -> None:
    data = await get_analytics(db_session)
    assert data["total_reviews"] == 0
    assert data["total_comments"] == 0
    assert data["average_score"] is None


@pytest.mark.asyncio
async def test_get_analytics_with_data(
    db_session: AsyncSession, sample_review: Review, sample_comments: list[PRComment]
) -> None:
    data = await get_analytics(db_session)
    assert data["total_reviews"] == 1
    assert data["total_comments"] == 2
    assert data["average_score"] == 8.5
    assert data["total_repositories"] == 1
