"""General utility functions."""

from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Any


def utcnow() -> datetime:
    """Return the current UTC datetime."""
    return datetime.now(timezone.utc)


def truncate(text: str, max_length: int = 500, suffix: str = "...") -> str:
    """Truncate text to max_length, appending suffix if trimmed."""
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def sha256_hex(data: str | bytes) -> str:
    """Return SHA-256 hex digest of the given data."""
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def parse_repo_full_name(full_name: str) -> tuple[str, str]:
    """Split 'owner/repo' into (owner, repo). Raises ValueError on bad input."""
    parts = full_name.split("/", 1)
    if len(parts) != 2 or not parts[0] or not parts[1]:
        raise ValueError(f"Invalid repository full name: '{full_name}'")
    return parts[0], parts[1]


def sanitize_for_github_comment(text: str) -> str:
    """Remove potentially harmful content from text destined for GitHub comments."""
    # Strip HTML tags
    cleaned = re.sub(r"<[^>]+>", "", text)
    # Limit length
    return truncate(cleaned, max_length=65536)


def estimate_tokens(text: str) -> int:
    """Rough token estimate (avg ~4 chars per token for English text)."""
    return max(1, len(text) // 4)


def chunk_text(text: str, max_chunk_size: int = 40000) -> list[str]:
    """Split text into chunks of approximately max_chunk_size characters.

    Attempts to split on line boundaries.
    """
    if len(text) <= max_chunk_size:
        return [text]

    chunks: list[str] = []
    lines = text.split("\n")
    current: list[str] = []
    current_size = 0

    for line in lines:
        line_len = len(line) + 1  # +1 for the newline
        if current_size + line_len > max_chunk_size and current:
            chunks.append("\n".join(current))
            current = []
            current_size = 0
        current.append(line)
        current_size += line_len

    if current:
        chunks.append("\n".join(current))

    return chunks


def format_duration(seconds: float) -> str:
    """Human-readable duration string."""
    if seconds < 1:
        return f"{seconds * 1000:.0f}ms"
    if seconds < 60:
        return f"{seconds:.1f}s"
    minutes = seconds / 60
    if minutes < 60:
        return f"{minutes:.1f}m"
    hours = minutes / 60
    return f"{hours:.1f}h"


def build_pagination_meta(
    total: int, page: int, page_size: int
) -> dict[str, Any]:
    """Build pagination metadata dict."""
    total_pages = max(1, (total + page_size - 1) // page_size)
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_prev": page > 1,
    }
