"""Orchestrates the full code review pipeline."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.models.models import (
    PRComment,
    Repository,
    Review,
    ReviewStatus,
    RuleCategory,
    RuleSet,
    Severity,
)
from app.services.diff_parser import format_diff_for_llm, parse_unified_diff
from app.services.github_client import GitHubClient
from app.services.llm_provider import (
    ReviewComment,
    ReviewResult,
    create_llm_client,
    parse_review_response,
)

logger = get_logger(__name__)


class ReviewService:
    """Coordinates diff parsing, LLM review, and GitHub comment posting."""

    def __init__(self, db: AsyncSession, settings: Settings | None = None) -> None:
        self._db = db
        self._settings = settings or get_settings()

    async def process_pull_request(
        self,
        repository: Repository,
        pr_number: int,
        installation_id: int | None = None,
        access_token: str | None = None,
    ) -> Review:
        """Run the full review pipeline for a pull request.

        1. Fetch the PR diff from GitHub
        2. Parse the diff
        3. Send to LLM for review
        4. Save results to the database
        5. Post comments back to GitHub
        """
        owner, repo_name = repository.full_name.split("/", 1)
        github = GitHubClient(
            access_token=access_token,
            installation_id=installation_id,
            settings=self._settings,
        )

        # Fetch PR metadata
        pr_data = await github.get_pull_request(owner, repo_name, pr_number)
        head_sha = pr_data["head"]["sha"]

        # Create review record
        review = Review(
            pr_number=pr_number,
            pr_title=pr_data["title"],
            pr_url=pr_data["html_url"],
            head_sha=head_sha,
            base_branch=pr_data["base"]["ref"],
            head_branch=pr_data["head"]["ref"],
            status=ReviewStatus.IN_PROGRESS,
            repository_id=repository.id,
            llm_provider=self._settings.llm_provider.value,
        )
        self._db.add(review)
        await self._db.flush()

        start_time = time.monotonic()

        try:
            # Fetch and parse diff
            diff_text = await github.get_pull_request_diff(owner, repo_name, pr_number)
            file_diffs = parse_unified_diff(diff_text)
            formatted_diff = format_diff_for_llm(file_diffs)

            # Determine custom instructions from ruleset
            custom_instructions: str | None = None
            if repository.ruleset_id:
                ruleset = await self._db.get(RuleSet, repository.ruleset_id)
                if ruleset:
                    custom_instructions = ruleset.custom_instructions

            # Call LLM
            llm_client = create_llm_client(self._settings)
            llm_response = await llm_client.review(formatted_diff, custom_instructions)
            result = parse_review_response(llm_response)

            # Update review record
            duration = time.monotonic() - start_time
            review.status = ReviewStatus.COMPLETED
            review.summary = result.summary
            review.score = result.score
            review.files_reviewed = len(file_diffs)
            review.issues_found = len(result.comments)
            review.llm_model = result.llm_response.model
            review.tokens_used = result.llm_response.total_tokens
            review.duration_seconds = duration
            review.completed_at = datetime.now(timezone.utc)

            # Save comments
            db_comments = self._save_comments(review, result)
            for comment in db_comments:
                self._db.add(comment)

            await self._db.flush()

            # Post to GitHub
            await self._post_review_to_github(
                github, owner, repo_name, pr_number, head_sha, review, result
            )

            logger.info(
                "Review completed",
                review_id=review.id,
                pr_number=pr_number,
                score=result.score,
                issues=len(result.comments),
                duration=f"{duration:.1f}s",
            )

        except Exception as exc:
            review.status = ReviewStatus.FAILED
            review.duration_seconds = time.monotonic() - start_time
            review.metadata_json = {"error": str(exc)}
            logger.error("Review failed", review_id=review.id, error=str(exc))
            raise

        return review

    def _save_comments(self, review: Review, result: ReviewResult) -> list[PRComment]:
        """Convert LLM review comments to database models."""
        db_comments: list[PRComment] = []
        for rc in result.comments:
            severity = _safe_enum(Severity, rc.severity, Severity.INFO)
            category = _safe_enum(RuleCategory, rc.category, RuleCategory.BEST_PRACTICES)
            db_comments.append(
                PRComment(
                    file_path=rc.file_path,
                    line_number=rc.line_number,
                    body=rc.body,
                    severity=severity,
                    category=category,
                    suggestion=rc.suggestion,
                    review_id=review.id,
                )
            )
        return db_comments

    async def _post_review_to_github(
        self,
        github: GitHubClient,
        owner: str,
        repo_name: str,
        pr_number: int,
        commit_id: str,
        review: Review,
        result: ReviewResult,
    ) -> None:
        """Post the review summary and inline comments to GitHub."""
        # Build summary body
        summary_body = self._format_summary(result)

        # Build inline comments
        inline_comments: list[dict[str, Any]] = []
        for rc in result.comments:
            if rc.line_number is not None:
                comment_body = f"**{rc.severity.upper()}** ({rc.category}): {rc.body}"
                if rc.suggestion:
                    comment_body += f"\n\n```suggestion\n{rc.suggestion}\n```"
                inline_comments.append({
                    "path": rc.file_path,
                    "line": rc.line_number,
                    "side": "RIGHT",
                    "body": comment_body,
                })

        try:
            await github.create_review(
                owner=owner,
                repo=repo_name,
                pr_number=pr_number,
                commit_id=commit_id,
                body=summary_body,
                event="COMMENT",
                comments=inline_comments[:50],  # GitHub limits per review
            )

            # Mark comments as posted
            stmt = select(PRComment).where(PRComment.review_id == review.id)
            result_rows = await self._db.execute(stmt)
            for comment in result_rows.scalars():
                comment.is_posted = True

        except Exception as exc:
            logger.warning("Failed to post review to GitHub", error=str(exc))

    def _format_summary(self, result: ReviewResult) -> str:
        """Format the review summary for GitHub."""
        score_emoji = _score_emoji(result.score)
        lines = [
            "## CodeReview AI Summary",
            "",
            f"**Score:** {score_emoji} {result.score:.1f}/10",
            f"**Issues Found:** {len(result.comments)}",
            "",
            result.summary,
            "",
        ]

        # Group comments by severity
        severity_counts: dict[str, int] = {}
        for c in result.comments:
            severity_counts[c.severity] = severity_counts.get(c.severity, 0) + 1

        if severity_counts:
            lines.append("### Issues by Severity")
            for sev in ("critical", "error", "warning", "info"):
                count = severity_counts.get(sev, 0)
                if count > 0:
                    lines.append(f"- **{sev.capitalize()}**: {count}")

        lines.append("")
        lines.append("---")
        lines.append("*Powered by [CodeReview AI](https://github.com/DeanKrotzer1111/codereview-ai)*")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Query helpers
# ---------------------------------------------------------------------------

async def get_reviews(
    db: AsyncSession,
    *,
    repository_id: int | None = None,
    status: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Review], int]:
    """Fetch reviews with filtering and pagination."""
    query = select(Review).order_by(Review.created_at.desc())
    count_query = select(func.count()).select_from(Review)

    if repository_id is not None:
        query = query.where(Review.repository_id == repository_id)
        count_query = count_query.where(Review.repository_id == repository_id)
    if status is not None:
        query = query.where(Review.status == status)
        count_query = count_query.where(Review.status == status)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    reviews = list(result.scalars().all())
    return reviews, total


async def get_review_by_id(db: AsyncSession, review_id: int) -> Review | None:
    """Fetch a single review by ID."""
    return await db.get(Review, review_id)


async def get_analytics(db: AsyncSession, user_id: int | None = None) -> dict[str, Any]:
    """Compute analytics for the dashboard."""
    # Total reviews
    total_q = select(func.count()).select_from(Review)
    total_result = await db.execute(total_q)
    total_reviews = total_result.scalar() or 0

    # Total comments
    comments_q = select(func.count()).select_from(PRComment)
    comments_result = await db.execute(comments_q)
    total_comments = comments_result.scalar() or 0

    # Total repos
    repos_q = select(func.count()).select_from(Repository)
    repos_result = await db.execute(repos_q)
    total_repositories = repos_result.scalar() or 0

    # Average score
    avg_q = select(func.avg(Review.score)).where(Review.score.isnot(None))
    avg_result = await db.execute(avg_q)
    average_score = avg_result.scalar()

    # Average issues per review
    avg_issues_q = select(func.avg(Review.issues_found))
    avg_issues_result = await db.execute(avg_issues_q)
    avg_issues = avg_issues_result.scalar() or 0.0

    # Reviews by status
    status_q = select(Review.status, func.count()).group_by(Review.status)
    status_result = await db.execute(status_q)
    reviews_by_status = {str(row[0].value if hasattr(row[0], 'value') else row[0]): row[1] for row in status_result}

    # Top categories
    cat_q = select(PRComment.category, func.count()).group_by(PRComment.category).order_by(
        func.count().desc()
    ).limit(10)
    cat_result = await db.execute(cat_q)
    top_categories = [
        {"category": str(row[0].value if hasattr(row[0], 'value') else row[0]), "count": row[1]}
        for row in cat_result
    ]

    # Top severities
    sev_q = select(PRComment.severity, func.count()).group_by(PRComment.severity).order_by(
        func.count().desc()
    )
    sev_result = await db.execute(sev_q)
    top_severity = [
        {"severity": str(row[0].value if hasattr(row[0], 'value') else row[0]), "count": row[1]}
        for row in sev_result
    ]

    return {
        "total_reviews": total_reviews,
        "total_comments": total_comments,
        "total_repositories": total_repositories,
        "average_score": round(float(average_score), 2) if average_score else None,
        "average_issues_per_review": round(float(avg_issues), 2),
        "reviews_by_status": reviews_by_status,
        "reviews_by_day": [],  # Would require date truncation — DB-specific
        "top_categories": top_categories,
        "top_severity": top_severity,
    }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _safe_enum(enum_cls: type, value: str, default: Any) -> Any:
    """Safely convert a string to an enum value, returning default on failure."""
    try:
        return enum_cls(value)
    except (ValueError, KeyError):
        return default


def _score_emoji(score: float) -> str:
    if score >= 8.0:
        return "+++"
    elif score >= 6.0:
        return "++"
    elif score >= 4.0:
        return "+-"
    else:
        return "--"
