"""GitHub API client for fetching PR data and posting review comments."""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.core.security import create_github_app_jwt

logger = get_logger(__name__)

BASE_URL = "https://api.github.com"


class GitHubClient:
    """Async client for GitHub REST API v3."""

    def __init__(
        self,
        access_token: str | None = None,
        installation_id: int | None = None,
        settings: Settings | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._access_token = access_token
        self._installation_id = installation_id
        self._installation_token: str | None = None

    def _headers(self, token: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    async def _get_installation_token(self) -> str:
        """Obtain an installation access token using the GitHub App JWT."""
        if self._installation_token:
            return self._installation_token

        private_key = self._settings.github_private_key
        if not private_key:
            raise ValueError("GitHub App private key is not configured")

        app_jwt = create_github_app_jwt(self._settings.github_app_id, private_key)
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{BASE_URL}/app/installations/{self._installation_id}/access_tokens",
                headers=self._headers(app_jwt),
            )
            response.raise_for_status()
            data: dict[str, Any] = response.json()
            self._installation_token = data["token"]
            return data["token"]

    async def _get_token(self) -> str:
        """Return the best available token."""
        if self._access_token:
            return self._access_token
        if self._installation_id:
            return await self._get_installation_token()
        raise ValueError("No authentication method configured")

    async def get_pull_request(self, owner: str, repo: str, pr_number: int) -> dict[str, Any]:
        """Fetch pull request details."""
        token = await self._get_token()
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{BASE_URL}/repos/{owner}/{repo}/pulls/{pr_number}",
                headers=self._headers(token),
            )
            response.raise_for_status()
            result: dict[str, Any] = response.json()
            return result

    async def get_pull_request_diff(self, owner: str, repo: str, pr_number: int) -> str:
        """Fetch the unified diff for a pull request."""
        token = await self._get_token()
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{BASE_URL}/repos/{owner}/{repo}/pulls/{pr_number}",
                headers={
                    **self._headers(token),
                    "Accept": "application/vnd.github.diff",
                },
            )
            response.raise_for_status()
            return response.text

    async def get_pull_request_files(
        self, owner: str, repo: str, pr_number: int
    ) -> list[dict[str, Any]]:
        """List files changed in a pull request."""
        token = await self._get_token()
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{BASE_URL}/repos/{owner}/{repo}/pulls/{pr_number}/files",
                headers=self._headers(token),
                params={"per_page": 100},
            )
            response.raise_for_status()
            result: list[dict[str, Any]] = response.json()
            return result

    async def create_review(
        self,
        owner: str,
        repo: str,
        pr_number: int,
        commit_id: str,
        body: str,
        event: str = "COMMENT",
        comments: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Create a pull request review with inline comments."""
        token = await self._get_token()
        payload: dict[str, Any] = {
            "commit_id": commit_id,
            "body": body,
            "event": event,
        }
        if comments:
            payload["comments"] = comments

        logger.info(
            "Creating PR review",
            owner=owner,
            repo=repo,
            pr_number=pr_number,
            num_comments=len(comments) if comments else 0,
        )

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{BASE_URL}/repos/{owner}/{repo}/pulls/{pr_number}/reviews",
                headers=self._headers(token),
                json=payload,
            )
            response.raise_for_status()
            result: dict[str, Any] = response.json()
            return result

    async def create_issue_comment(
        self, owner: str, repo: str, issue_number: int, body: str
    ) -> dict[str, Any]:
        """Post a general comment on a pull request (issue-level)."""
        token = await self._get_token()
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{BASE_URL}/repos/{owner}/{repo}/issues/{issue_number}/comments",
                headers=self._headers(token),
                json={"body": body},
            )
            response.raise_for_status()
            result: dict[str, Any] = response.json()
            return result

    async def get_user(self, token: str | None = None) -> dict[str, Any]:
        """Fetch the authenticated user's profile."""
        _token = token or await self._get_token()
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{BASE_URL}/user",
                headers=self._headers(_token),
            )
            response.raise_for_status()
            result: dict[str, Any] = response.json()
            return result

    async def get_user_repos(
        self, token: str | None = None, per_page: int = 30
    ) -> list[dict[str, Any]]:
        """List repositories the authenticated user has access to."""
        _token = token or await self._get_token()
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{BASE_URL}/user/repos",
                headers=self._headers(_token),
                params={"per_page": per_page, "sort": "updated"},
            )
            response.raise_for_status()
            result: list[dict[str, Any]] = response.json()
            return result
