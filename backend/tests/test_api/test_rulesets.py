"""Tests for the rulesets API endpoints."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.models.models import RuleSet


@pytest.mark.asyncio
async def test_list_rulesets_unauthorized(client: AsyncClient) -> None:
    response = await client.get("/api/rulesets")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_rulesets(
    client: AsyncClient, auth_headers: dict, sample_ruleset: RuleSet
) -> None:
    response = await client.get("/api/rulesets", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["name"] == "default"


@pytest.mark.asyncio
async def test_create_ruleset(client: AsyncClient, auth_headers: dict) -> None:
    payload = {
        "name": "strict-security",
        "description": "Security-focused ruleset",
        "categories": ["security"],
        "rules": {"check_sql_injection": True, "check_xss": True},
        "severity_threshold": "warning",
        "max_comments_per_file": 5,
        "max_comments_per_review": 20,
        "custom_instructions": "Focus primarily on OWASP Top 10 vulnerabilities.",
    }
    response = await client.post("/api/rulesets", json=payload, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "strict-security"
    assert data["categories"] == ["security"]
    assert data["rules"]["check_sql_injection"] is True


@pytest.mark.asyncio
async def test_create_duplicate_ruleset(
    client: AsyncClient, auth_headers: dict, sample_ruleset: RuleSet
) -> None:
    payload = {"name": "default", "description": "Another default"}
    response = await client.post("/api/rulesets", json=payload, headers=auth_headers)
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_get_ruleset(
    client: AsyncClient, auth_headers: dict, sample_ruleset: RuleSet
) -> None:
    response = await client.get(f"/api/rulesets/{sample_ruleset.id}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["name"] == "default"


@pytest.mark.asyncio
async def test_update_ruleset(
    client: AsyncClient, auth_headers: dict, sample_ruleset: RuleSet
) -> None:
    response = await client.patch(
        f"/api/rulesets/{sample_ruleset.id}",
        json={"description": "Updated description", "max_comments_per_file": 15},
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["description"] == "Updated description"
    assert data["max_comments_per_file"] == 15


@pytest.mark.asyncio
async def test_delete_ruleset(
    client: AsyncClient, auth_headers: dict, sample_ruleset: RuleSet
) -> None:
    response = await client.delete(f"/api/rulesets/{sample_ruleset.id}", headers=auth_headers)
    assert response.status_code == 204
