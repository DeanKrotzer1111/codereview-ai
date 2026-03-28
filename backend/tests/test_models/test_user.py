"""Tests for the User model."""

from __future__ import annotations

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import User


@pytest.mark.asyncio
async def test_create_user(db_session: AsyncSession) -> None:
    user = User(
        github_id=54321,
        username="newuser",
        email="new@example.com",
    )
    db_session.add(user)
    await db_session.flush()

    assert user.id is not None
    assert user.github_id == 54321
    assert user.username == "newuser"
    assert user.is_active is True


@pytest.mark.asyncio
async def test_user_repr(sample_user: User) -> None:
    assert "testuser" in repr(sample_user)


@pytest.mark.asyncio
async def test_user_unique_github_id(db_session: AsyncSession, sample_user: User) -> None:
    duplicate = User(github_id=sample_user.github_id, username="another")
    db_session.add(duplicate)
    with pytest.raises(Exception):
        await db_session.flush()


@pytest.mark.asyncio
async def test_user_unique_username(db_session: AsyncSession, sample_user: User) -> None:
    duplicate = User(github_id=99999, username=sample_user.username)
    db_session.add(duplicate)
    with pytest.raises(Exception):
        await db_session.flush()


@pytest.mark.asyncio
async def test_query_user_by_github_id(db_session: AsyncSession, sample_user: User) -> None:
    stmt = select(User).where(User.github_id == 12345)
    result = await db_session.execute(stmt)
    user = result.scalar_one()
    assert user.username == "testuser"
