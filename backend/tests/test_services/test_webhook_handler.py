"""Tests for the webhook handler service."""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Repository
from app.services.webhook_handler import WebhookHandler, REVIEWABLE_ACTIONS


def test_reviewable_actions() -> None:
    assert "opened" in REVIEWABLE_ACTIONS
    assert "synchronize" in REVIEWABLE_ACTIONS
    assert "reopened" in REVIEWABLE_ACTIONS
    assert "closed" not in REVIEWABLE_ACTIONS


@pytest.mark.asyncio
async def test_handle_ping_event(db_session: AsyncSession) -> None:
    handler = WebhookHandler(db_session)
    result = await handler.handle_event("ping", {"action": "ping"})
    assert result["status"] == "pong"


@pytest.mark.asyncio
async def test_handle_unknown_event(db_session: AsyncSession) -> None:
    handler = WebhookHandler(db_session)
    result = await handler.handle_event("star", {"action": "created"})
    assert result["status"] == "ignored"


@pytest.mark.asyncio
async def test_handle_pr_non_reviewable_action(db_session: AsyncSession) -> None:
    handler = WebhookHandler(db_session)
    result = await handler.handle_event("pull_request", {
        "action": "closed",
        "pull_request": {},
        "repository": {"id": 1},
    })
    assert result["status"] == "ignored"
    assert "closed" in result["reason"]


@pytest.mark.asyncio
async def test_handle_pr_unknown_repository(db_session: AsyncSession) -> None:
    handler = WebhookHandler(db_session)
    result = await handler.handle_event("pull_request", {
        "action": "opened",
        "pull_request": {"number": 1, "head": {"sha": "abc"}, "base": {"ref": "main"}},
        "repository": {"id": 999999},
    })
    assert result["status"] == "ignored"
    assert "not registered" in result["reason"]


@pytest.mark.asyncio
async def test_handle_pr_disabled_repo(
    db_session: AsyncSession, sample_repository: Repository
) -> None:
    sample_repository.auto_review = False
    await db_session.flush()

    handler = WebhookHandler(db_session)
    result = await handler.handle_event("pull_request", {
        "action": "opened",
        "pull_request": {"number": 1, "head": {"sha": "abc"}, "base": {"ref": "main"}},
        "repository": {"id": sample_repository.github_id},
    })
    assert result["status"] == "ignored"
    assert "disabled" in result["reason"]


@pytest.mark.asyncio
async def test_handle_installation_event(db_session: AsyncSession) -> None:
    handler = WebhookHandler(db_session)
    result = await handler.handle_event("installation", {
        "action": "created",
        "installation": {"id": 12345},
        "sender": {"login": "testuser"},
    })
    assert result["status"] == "installation_acknowledged"
