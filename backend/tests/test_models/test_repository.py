"""Tests for the Repository model."""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Repository, User


@pytest.mark.asyncio
async def test_create_repository(db_session: AsyncSession, sample_user: User) -> None:
    repo = Repository(
        github_id=55555,
        full_name="testuser/another-repo",
        name="another-repo",
        language="go",
        owner_id=sample_user.id,
    )
    db_session.add(repo)
    await db_session.flush()

    assert repo.id is not None
    assert repo.is_active is True
    assert repo.auto_review is True
    assert repo.default_branch == "main"


@pytest.mark.asyncio
async def test_repository_repr(sample_repository: Repository) -> None:
    assert "testuser/test-repo" in repr(sample_repository)


@pytest.mark.asyncio
async def test_repository_owner_relationship(sample_repository: Repository) -> None:
    assert sample_repository.owner is not None
    assert sample_repository.owner.username == "testuser"


@pytest.mark.asyncio
async def test_repository_ruleset_relationship(sample_repository: Repository) -> None:
    assert sample_repository.ruleset is not None
    assert sample_repository.ruleset.name == "default"
