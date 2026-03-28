"""Tests for the RuleSet model."""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import RuleSet


@pytest.mark.asyncio
async def test_create_ruleset(db_session: AsyncSession) -> None:
    ruleset = RuleSet(
        name="performance",
        description="Performance-focused rules",
        categories=["performance"],
        rules={"check_n_plus_one": True, "check_memory_leaks": True},
    )
    db_session.add(ruleset)
    await db_session.flush()

    assert ruleset.id is not None
    assert ruleset.is_default is False
    assert ruleset.max_comments_per_file == 10


@pytest.mark.asyncio
async def test_ruleset_repr(sample_ruleset: RuleSet) -> None:
    assert "default" in repr(sample_ruleset)


@pytest.mark.asyncio
async def test_ruleset_unique_name(db_session: AsyncSession, sample_ruleset: RuleSet) -> None:
    duplicate = RuleSet(name="default")
    db_session.add(duplicate)
    with pytest.raises(Exception):
        await db_session.flush()
