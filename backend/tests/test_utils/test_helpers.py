"""Tests for utility helper functions."""

from __future__ import annotations

import pytest

from app.utils.helpers import (
    build_pagination_meta,
    chunk_text,
    estimate_tokens,
    format_duration,
    parse_repo_full_name,
    sanitize_for_github_comment,
    sha256_hex,
    truncate,
    utcnow,
)


def test_utcnow_has_timezone() -> None:
    now = utcnow()
    assert now.tzinfo is not None


def test_truncate_short_text() -> None:
    assert truncate("hello", 100) == "hello"


def test_truncate_long_text() -> None:
    result = truncate("a" * 100, 10)
    assert len(result) == 10
    assert result.endswith("...")


def test_truncate_custom_suffix() -> None:
    result = truncate("a" * 100, 12, suffix="~~")
    assert result.endswith("~~")
    assert len(result) == 12


def test_sha256_hex_string() -> None:
    digest = sha256_hex("hello")
    assert len(digest) == 64
    assert digest == sha256_hex("hello")  # deterministic


def test_sha256_hex_bytes() -> None:
    digest = sha256_hex(b"hello")
    assert len(digest) == 64


def test_parse_repo_full_name_valid() -> None:
    owner, repo = parse_repo_full_name("octocat/hello-world")
    assert owner == "octocat"
    assert repo == "hello-world"


def test_parse_repo_full_name_invalid() -> None:
    with pytest.raises(ValueError):
        parse_repo_full_name("invalid")

    with pytest.raises(ValueError):
        parse_repo_full_name("/repo")

    with pytest.raises(ValueError):
        parse_repo_full_name("owner/")


def test_sanitize_for_github_comment() -> None:
    result = sanitize_for_github_comment("<script>alert('xss')</script>Hello")
    assert "<script>" not in result
    assert "Hello" in result


def test_sanitize_for_github_comment_long() -> None:
    long_text = "x" * 100000
    result = sanitize_for_github_comment(long_text)
    assert len(result) <= 65536


def test_estimate_tokens() -> None:
    assert estimate_tokens("") == 1  # min 1
    assert estimate_tokens("hello world how are you") > 0


def test_chunk_text_small() -> None:
    chunks = chunk_text("hello", max_chunk_size=100)
    assert len(chunks) == 1
    assert chunks[0] == "hello"


def test_chunk_text_large() -> None:
    text = "\n".join(f"line {i}" for i in range(1000))
    chunks = chunk_text(text, max_chunk_size=100)
    assert len(chunks) > 1
    # Reassembled content should match
    reassembled = "\n".join(chunks)
    assert reassembled == text


def test_format_duration_milliseconds() -> None:
    assert "ms" in format_duration(0.5)


def test_format_duration_seconds() -> None:
    result = format_duration(5.0)
    assert "s" in result


def test_format_duration_minutes() -> None:
    result = format_duration(120.0)
    assert "m" in result


def test_format_duration_hours() -> None:
    result = format_duration(7200.0)
    assert "h" in result


def test_build_pagination_meta() -> None:
    meta = build_pagination_meta(total=100, page=2, page_size=10)
    assert meta["total"] == 100
    assert meta["page"] == 2
    assert meta["total_pages"] == 10
    assert meta["has_next"] is True
    assert meta["has_prev"] is True


def test_build_pagination_meta_first_page() -> None:
    meta = build_pagination_meta(total=50, page=1, page_size=20)
    assert meta["has_prev"] is False
    assert meta["has_next"] is True


def test_build_pagination_meta_last_page() -> None:
    meta = build_pagination_meta(total=50, page=3, page_size=20)
    assert meta["has_next"] is False
    assert meta["has_prev"] is True
