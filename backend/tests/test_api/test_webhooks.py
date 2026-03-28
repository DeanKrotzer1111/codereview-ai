"""Tests for the webhook endpoint."""

from __future__ import annotations

import hashlib
import hmac
import json

import pytest
from httpx import AsyncClient

from app.models.models import Repository


@pytest.mark.asyncio
async def test_webhook_ping(client: AsyncClient) -> None:
    response = await client.post(
        "/api/webhooks/github",
        json={"action": "ping"},
        headers={"X-GitHub-Event": "ping", "X-Hub-Signature-256": ""},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "pong"


@pytest.mark.asyncio
async def test_webhook_unhandled_event(client: AsyncClient) -> None:
    response = await client.post(
        "/api/webhooks/github",
        json={"action": "created"},
        headers={"X-GitHub-Event": "star", "X-Hub-Signature-256": ""},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "ignored"


@pytest.mark.asyncio
async def test_webhook_pr_unknown_repo(client: AsyncClient) -> None:
    payload = {
        "action": "opened",
        "number": 1,
        "pull_request": {
            "number": 1,
            "title": "Test PR",
            "head": {"sha": "abc123", "ref": "feature"},
            "base": {"ref": "main"},
        },
        "repository": {"id": 999999, "full_name": "unknown/repo"},
    }
    response = await client.post(
        "/api/webhooks/github",
        json=payload,
        headers={"X-GitHub-Event": "pull_request", "X-Hub-Signature-256": ""},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ignored"
    assert "not registered" in data["reason"]


@pytest.mark.asyncio
async def test_webhook_pr_ignored_action(client: AsyncClient) -> None:
    payload = {
        "action": "closed",
        "pull_request": {},
        "repository": {"id": 1},
    }
    response = await client.post(
        "/api/webhooks/github",
        json=payload,
        headers={"X-GitHub-Event": "pull_request", "X-Hub-Signature-256": ""},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "ignored"
