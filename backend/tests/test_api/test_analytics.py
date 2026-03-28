"""Tests for the analytics API endpoints."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.models.models import PRComment, Review


@pytest.mark.asyncio
async def test_analytics_unauthorized(client: AsyncClient) -> None:
    response = await client.get("/api/analytics")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_analytics_empty(client: AsyncClient, auth_headers: dict) -> None:
    response = await client.get("/api/analytics", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total_reviews"] == 0
    assert data["total_comments"] == 0
    assert data["total_repositories"] == 0


@pytest.mark.asyncio
async def test_analytics_with_data(
    client: AsyncClient,
    auth_headers: dict,
    sample_review: Review,
    sample_comments: list[PRComment],
) -> None:
    response = await client.get("/api/analytics", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total_reviews"] == 1
    assert data["total_comments"] == 2
    assert data["total_repositories"] == 1
    assert data["average_score"] == 8.5
