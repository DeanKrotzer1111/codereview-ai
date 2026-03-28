"""In-memory rate limiter with sliding window."""

from __future__ import annotations

import time
from collections import defaultdict
from dataclasses import dataclass, field

from fastapi import HTTPException, Request, status


@dataclass
class _TokenBucket:
    """Simple sliding-window rate limiter per key."""

    max_requests: int
    window_seconds: float
    _requests: dict[str, list[float]] = field(default_factory=lambda: defaultdict(list))

    def _cleanup(self, key: str) -> None:
        cutoff = time.monotonic() - self.window_seconds
        self._requests[key] = [t for t in self._requests[key] if t > cutoff]

    def is_allowed(self, key: str) -> bool:
        self._cleanup(key)
        if len(self._requests[key]) >= self.max_requests:
            return False
        self._requests[key].append(time.monotonic())
        return True

    def remaining(self, key: str) -> int:
        self._cleanup(key)
        return max(0, self.max_requests - len(self._requests[key]))

    def reset(self, key: str) -> None:
        self._requests.pop(key, None)


# Global rate limiter instances
api_limiter = _TokenBucket(max_requests=60, window_seconds=60.0)
review_limiter = _TokenBucket(max_requests=30, window_seconds=3600.0)


def _get_client_key(request: Request) -> str:
    """Extract a client identifier from the request."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


async def check_rate_limit(request: Request) -> None:
    """FastAPI dependency that enforces API rate limits."""
    key = _get_client_key(request)
    if not api_limiter.is_allowed(key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later.",
            headers={"Retry-After": "60"},
        )
