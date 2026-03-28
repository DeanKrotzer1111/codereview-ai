"""Shared test fixtures."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import Settings, Environment, LLMProvider
from app.core.database import Base, get_db
from app.core.security import create_access_token
from app.main import create_app
from app.models.models import PRComment, Repository, Review, ReviewStatus, RuleSet, Severity, RuleCategory, User

# ---------------------------------------------------------------------------
# Test database
# ---------------------------------------------------------------------------

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestSessionLocal = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)


# ---------------------------------------------------------------------------
# Settings override
# ---------------------------------------------------------------------------

def get_test_settings() -> Settings:
    return Settings(
        app_env=Environment.TESTING,
        app_debug=True,
        app_secret_key="test-secret-key",
        database_url=TEST_DATABASE_URL,
        github_client_id="test-client-id",
        github_client_secret="test-client-secret",
        github_webhook_secret="test-webhook-secret",
        llm_provider=LLMProvider.ANTHROPIC,
        anthropic_api_key="test-key",
    )


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with TestSessionLocal() as session:
        yield session
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    app = create_app()

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def test_settings() -> Settings:
    return get_test_settings()


@pytest.fixture
def auth_headers(test_settings: Settings) -> dict[str, str]:
    token = create_access_token(
        data={"sub": "1", "username": "testuser", "github_id": 12345},
        settings=test_settings,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def sample_user(db_session: AsyncSession) -> User:
    user = User(
        github_id=12345,
        username="testuser",
        email="test@example.com",
        avatar_url="https://avatars.githubusercontent.com/u/12345",
    )
    db_session.add(user)
    await db_session.flush()
    return user


@pytest_asyncio.fixture
async def sample_ruleset(db_session: AsyncSession) -> RuleSet:
    ruleset = RuleSet(
        name="default",
        description="Default review rules",
        is_default=True,
        categories=["security", "performance", "style", "bugs"],
        rules={"max_line_length": 120},
        severity_threshold="info",
    )
    db_session.add(ruleset)
    await db_session.flush()
    return ruleset


@pytest_asyncio.fixture
async def sample_repository(
    db_session: AsyncSession, sample_user: User, sample_ruleset: RuleSet
) -> Repository:
    repo = Repository(
        github_id=99999,
        full_name="testuser/test-repo",
        name="test-repo",
        description="A test repository",
        default_branch="main",
        language="python",
        owner_id=sample_user.id,
        ruleset_id=sample_ruleset.id,
    )
    db_session.add(repo)
    await db_session.flush()
    return repo


@pytest_asyncio.fixture
async def sample_review(
    db_session: AsyncSession, sample_repository: Repository, sample_user: User
) -> Review:
    review = Review(
        pr_number=42,
        pr_title="Add new feature",
        pr_url="https://github.com/testuser/test-repo/pull/42",
        head_sha="abc123def456abc123def456abc123def456abc1",
        base_branch="main",
        head_branch="feature/new-thing",
        status=ReviewStatus.COMPLETED,
        summary="Good overall quality.",
        score=8.5,
        files_reviewed=3,
        issues_found=2,
        llm_provider="anthropic",
        llm_model="claude-sonnet-4-20250514",
        tokens_used=1500,
        duration_seconds=4.2,
        repository_id=sample_repository.id,
        user_id=sample_user.id,
    )
    db_session.add(review)
    await db_session.flush()
    return review


@pytest_asyncio.fixture
async def sample_comments(db_session: AsyncSession, sample_review: Review) -> list[PRComment]:
    comments = [
        PRComment(
            file_path="src/main.py",
            line_number=10,
            body="Consider using a context manager here.",
            severity=Severity.WARNING,
            category=RuleCategory.BEST_PRACTICES,
            review_id=sample_review.id,
        ),
        PRComment(
            file_path="src/utils.py",
            line_number=25,
            body="SQL injection vulnerability.",
            severity=Severity.CRITICAL,
            category=RuleCategory.SECURITY,
            suggestion="Use parameterized queries instead.",
            review_id=sample_review.id,
        ),
    ]
    for c in comments:
        db_session.add(c)
    await db_session.flush()
    return comments
