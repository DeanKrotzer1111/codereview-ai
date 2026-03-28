"""Handle incoming GitHub webhook events."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.models.models import Repository, Review, ReviewStatus, User
from app.services.review_service import ReviewService

logger = get_logger(__name__)

# PR actions that should trigger a review
REVIEWABLE_ACTIONS = {"opened", "synchronize", "reopened"}


class WebhookHandler:
    """Process GitHub webhook events and dispatch review jobs."""

    def __init__(self, db: AsyncSession, settings: Settings | None = None) -> None:
        self._db = db
        self._settings = settings or get_settings()

    async def handle_event(self, event_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Route a webhook event to the appropriate handler."""
        if event_type == "pull_request":
            return await self._handle_pull_request(payload)
        elif event_type == "installation":
            return await self._handle_installation(payload)
        elif event_type == "ping":
            return {"status": "pong"}
        else:
            logger.debug("Unhandled event type", event_type=event_type)
            return {"status": "ignored", "reason": f"Unhandled event type: {event_type}"}

    async def _handle_pull_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Handle pull_request events — trigger reviews for new/updated PRs."""
        action = payload.get("action", "")
        pr_data = payload.get("pull_request", {})
        repo_data = payload.get("repository", {})
        installation = payload.get("installation", {})

        if action not in REVIEWABLE_ACTIONS:
            return {"status": "ignored", "reason": f"Action '{action}' does not trigger review"}

        # Look up or skip unknown repository
        repo_github_id = repo_data.get("id")
        stmt = select(Repository).where(Repository.github_id == repo_github_id)
        result = await self._db.execute(stmt)
        repository = result.scalar_one_or_none()

        if repository is None:
            logger.info("Repository not registered, skipping", github_id=repo_github_id)
            return {"status": "ignored", "reason": "Repository not registered"}

        if not repository.is_active or not repository.auto_review:
            return {"status": "ignored", "reason": "Auto-review disabled for this repository"}

        # Check for existing in-progress review for this PR+SHA
        pr_number = pr_data.get("number", 0)
        head_sha = pr_data.get("head", {}).get("sha", "")
        existing_stmt = (
            select(Review)
            .where(
                Review.repository_id == repository.id,
                Review.pr_number == pr_number,
                Review.head_sha == head_sha,
                Review.status.in_([ReviewStatus.PENDING, ReviewStatus.IN_PROGRESS]),
            )
        )
        existing_result = await self._db.execute(existing_stmt)
        if existing_result.scalar_one_or_none():
            return {"status": "ignored", "reason": "Review already in progress for this SHA"}

        # Trigger the review
        installation_id = installation.get("id") if installation else None
        review_service = ReviewService(self._db, self._settings)

        try:
            review = await review_service.process_pull_request(
                repository=repository,
                pr_number=pr_number,
                installation_id=installation_id,
            )
            return {
                "status": "review_created",
                "review_id": review.id,
                "pr_number": pr_number,
            }
        except Exception as exc:
            logger.error(
                "Failed to process pull request",
                pr_number=pr_number,
                error=str(exc),
            )
            return {"status": "error", "error": str(exc)}

    async def _handle_installation(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Handle GitHub App installation events."""
        action = payload.get("action", "")
        installation = payload.get("installation", {})
        sender = payload.get("sender", {})

        logger.info(
            "Installation event",
            action=action,
            installation_id=installation.get("id"),
            sender=sender.get("login"),
        )

        if action in ("created", "new_permissions_accepted"):
            # Could auto-register repositories here
            return {"status": "installation_acknowledged", "action": action}

        return {"status": "ignored", "reason": f"Installation action '{action}' not handled"}
