"""Tests for authentication endpoints."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_login_url(client: AsyncClient) -> None:
    response = await client.get("/api/auth/login")
    assert response.status_code == 200
    data = response.json()
    assert "url" in data
    assert "github.com/login/oauth/authorize" in data["url"]
    assert "client_id" in data["url"]


@pytest.mark.asyncio
async def test_callback_missing_code(client: AsyncClient) -> None:
    response = await client.post("/api/auth/callback", json={})
    assert response.status_code == 422  # Validation error


@pytest.mark.asyncio
async def test_get_me_unauthorized(client: AsyncClient) -> None:
    response = await client.get("/api/auth/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_me_invalid_token(client: AsyncClient) -> None:
    response = await client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )
    assert response.status_code == 401
