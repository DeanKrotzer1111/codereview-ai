"""Tests for the repositories API endpoints."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.models.models import Repository, User


@pytest.mark.asyncio
async def test_list_repositories_unauthorized(client: AsyncClient) -> None:
    response = await client.get("/api/repositories")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_repositories_empty(client: AsyncClient, auth_headers: dict) -> None:
    response = await client.get("/api/repositories", headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_create_repository(
    client: AsyncClient, auth_headers: dict, sample_user: User
) -> None:
    payload = {
        "github_id": 111222,
        "full_name": "testuser/new-repo",
        "name": "new-repo",
        "description": "A brand new repo",
        "default_branch": "main",
        "language": "typescript",
        "auto_review": True,
    }
    response = await client.post("/api/repositories", json=payload, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["full_name"] == "testuser/new-repo"
    assert data["language"] == "typescript"
    assert data["auto_review"] is True


@pytest.mark.asyncio
async def test_create_duplicate_repository(
    client: AsyncClient, auth_headers: dict, sample_repository: Repository
) -> None:
    payload = {
        "github_id": sample_repository.github_id,
        "full_name": "testuser/test-repo",
        "name": "test-repo",
    }
    response = await client.post("/api/repositories", json=payload, headers=auth_headers)
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_get_repository(
    client: AsyncClient, auth_headers: dict, sample_repository: Repository
) -> None:
    response = await client.get(
        f"/api/repositories/{sample_repository.id}", headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["full_name"] == "testuser/test-repo"


@pytest.mark.asyncio
async def test_update_repository(
    client: AsyncClient, auth_headers: dict, sample_repository: Repository
) -> None:
    response = await client.patch(
        f"/api/repositories/{sample_repository.id}",
        json={"auto_review": False},
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["auto_review"] is False


@pytest.mark.asyncio
async def test_delete_repository(
    client: AsyncClient, auth_headers: dict, sample_repository: Repository
) -> None:
    response = await client.delete(
        f"/api/repositories/{sample_repository.id}", headers=auth_headers
    )
    assert response.status_code == 204
