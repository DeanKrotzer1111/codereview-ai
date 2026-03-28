"""Tests for the PRComment model."""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import PRComment, Review, RuleCategory, Severity


@pytest.mark.asyncio
async def test_create_pr_comment(db_session: AsyncSession, sample_review: Review) -> None:
    comment = PRComment(
        file_path="src/handler.py",
        line_number=42,
        body="Potential null dereference",
        severity=Severity.ERROR,
        category=RuleCategory.BUGS,
        review_id=sample_review.id,
    )
    db_session.add(comment)
    await db_session.flush()

    assert comment.id is not None
    assert comment.is_posted is False
    assert comment.side == "RIGHT"


@pytest.mark.asyncio
async def test_pr_comment_repr(sample_comments: list[PRComment]) -> None:
    assert "src/main.py" in repr(sample_comments[0])


@pytest.mark.asyncio
async def test_pr_comment_with_suggestion(
    db_session: AsyncSession, sample_review: Review
) -> None:
    comment = PRComment(
        file_path="test.py",
        line_number=10,
        body="Use f-string",
        severity=Severity.INFO,
        category=RuleCategory.STYLE,
        suggestion='f"Hello {name}"',
        review_id=sample_review.id,
    )
    db_session.add(comment)
    await db_session.flush()
    assert comment.suggestion is not None


@pytest.mark.asyncio
async def test_pr_comment_review_relationship(sample_comments: list[PRComment]) -> None:
    assert sample_comments[0].review is not None
    assert sample_comments[0].review.pr_number == 42
