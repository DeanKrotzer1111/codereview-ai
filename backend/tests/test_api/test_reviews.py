"""Tests for the reviews API endpoints."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.models.models import Review


@pytest.mark.asyncio
async def test_list_reviews_unauthorized(client: AsyncClient) -> None:
    response = await client.get("/api/reviews")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_reviews_empty(client: AsyncClient, auth_headers: dict) -> None:
    response = await client.get("/api/reviews", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_list_reviews_with_data(
    client: AsyncClient, auth_headers: dict, sample_review: Review
) -> None:
    response = await client.get("/api/reviews", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["pr_number"] == 42


@pytest.mark.asyncio
async def test_list_reviews_pagination(
    client: AsyncClient, auth_headers: dict, sample_review: Review
) -> None:
    response = await client.get("/api/reviews?page=1&page_size=10", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 1
    assert data["page_size"] == 10


@pytest.mark.asyncio
async def test_get_review_by_id(
    client: AsyncClient, auth_headers: dict, sample_review: Review
) -> None:
    response = await client.get(f"/api/reviews/{sample_review.id}", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == sample_review.id
    assert data["pr_number"] == 42
    assert data["status"] == "completed"
    assert data["score"] == 8.5


@pytest.mark.asyncio
async def test_get_review_not_found(client: AsyncClient, auth_headers: dict) -> None:
    response = await client.get("/api/reviews/99999", headers=auth_headers)
    assert response.status_code == 404
