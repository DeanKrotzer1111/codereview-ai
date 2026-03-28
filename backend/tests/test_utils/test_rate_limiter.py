"""Tests for the rate limiter."""

from __future__ import annotations

import pytest

from app.core.rate_limiter import _TokenBucket


def test_token_bucket_allows_requests() -> None:
    bucket = _TokenBucket(max_requests=5, window_seconds=60.0)
    for _ in range(5):
        assert bucket.is_allowed("test-key") is True


def test_token_bucket_blocks_excess() -> None:
    bucket = _TokenBucket(max_requests=3, window_seconds=60.0)
    for _ in range(3):
        bucket.is_allowed("test-key")
    assert bucket.is_allowed("test-key") is False


def test_token_bucket_remaining() -> None:
    bucket = _TokenBucket(max_requests=5, window_seconds=60.0)
    assert bucket.remaining("key") == 5
    bucket.is_allowed("key")
    assert bucket.remaining("key") == 4


def test_token_bucket_reset() -> None:
    bucket = _TokenBucket(max_requests=2, window_seconds=60.0)
    bucket.is_allowed("key")
    bucket.is_allowed("key")
    assert bucket.remaining("key") == 0
    bucket.reset("key")
    assert bucket.remaining("key") == 2


def test_token_bucket_separate_keys() -> None:
    bucket = _TokenBucket(max_requests=1, window_seconds=60.0)
    assert bucket.is_allowed("key-a") is True
    assert bucket.is_allowed("key-a") is False
    assert bucket.is_allowed("key-b") is True
