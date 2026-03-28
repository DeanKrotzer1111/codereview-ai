"""Tests for the GitHub client service."""

from __future__ import annotations

import pytest

from app.services.github_client import GitHubClient, BASE_URL


def test_github_client_base_url() -> None:
    assert BASE_URL == "https://api.github.com"


def test_github_client_init_with_token() -> None:
    client = GitHubClient(access_token="test-token")
    assert client._access_token == "test-token"


def test_github_client_init_with_installation() -> None:
    client = GitHubClient(installation_id=12345)
    assert client._installation_id == 12345


def test_github_client_headers() -> None:
    client = GitHubClient(access_token="test-token")
    headers = client._headers("my-token")
    assert headers["Authorization"] == "Bearer my-token"
    assert "application/vnd.github+json" in headers["Accept"]


@pytest.mark.asyncio
async def test_github_client_no_auth_raises() -> None:
    client = GitHubClient()
    with pytest.raises(ValueError, match="No authentication"):
        await client._get_token()
