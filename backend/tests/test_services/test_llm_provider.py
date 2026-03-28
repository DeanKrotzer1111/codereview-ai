"""Tests for the LLM provider service."""

from __future__ import annotations

import json

import pytest

from app.core.config import LLMProvider, Settings
from app.services.llm_provider import (
    LLMResponse,
    ReviewComment,
    ReviewResult,
    create_llm_client,
    parse_review_response,
    AnthropicClient,
    OpenAIClient,
    SYSTEM_PROMPT,
    _build_user_prompt,
)


def test_llm_response_token_usage() -> None:
    resp = LLMResponse(
        content="{}",
        model="gpt-4",
        provider="openai",
        prompt_tokens=100,
        completion_tokens=50,
        total_tokens=150,
    )
    assert resp.token_usage == 150


def test_parse_review_response_valid_json() -> None:
    content = json.dumps({
        "summary": "Code looks solid.",
        "score": 9.0,
        "comments": [
            {
                "file_path": "main.py",
                "line_number": 10,
                "severity": "info",
                "category": "style",
                "body": "Consider using f-string.",
                "suggestion": None,
            }
        ],
    })
    resp = LLMResponse(
        content=content, model="test", provider="test",
        prompt_tokens=0, completion_tokens=0, total_tokens=0,
    )
    result = parse_review_response(resp)
    assert result.summary == "Code looks solid."
    assert result.score == 9.0
    assert len(result.comments) == 1
    assert result.comments[0].file_path == "main.py"


def test_parse_review_response_invalid_json() -> None:
    resp = LLMResponse(
        content="not json at all",
        model="test", provider="test",
        prompt_tokens=0, completion_tokens=0, total_tokens=0,
    )
    result = parse_review_response(resp)
    assert result.score == 0.0
    assert result.comments == []
    assert "Failed" in result.summary


def test_parse_review_response_missing_fields() -> None:
    resp = LLMResponse(
        content="{}",
        model="test", provider="test",
        prompt_tokens=0, completion_tokens=0, total_tokens=0,
    )
    result = parse_review_response(resp)
    assert result.summary == "No summary provided."
    assert result.score == 0.0
    assert result.comments == []


def test_create_llm_client_anthropic() -> None:
    settings = Settings(
        llm_provider=LLMProvider.ANTHROPIC,
        anthropic_api_key="sk-test",
        database_url="sqlite+aiosqlite:///:memory:",
    )
    client = create_llm_client(settings)
    assert isinstance(client, AnthropicClient)


def test_create_llm_client_openai() -> None:
    settings = Settings(
        llm_provider=LLMProvider.OPENAI,
        openai_api_key="sk-test",
        database_url="sqlite+aiosqlite:///:memory:",
    )
    client = create_llm_client(settings)
    assert isinstance(client, OpenAIClient)


def test_create_llm_client_missing_key() -> None:
    settings = Settings(
        llm_provider=LLMProvider.OPENAI,
        openai_api_key="",
        database_url="sqlite+aiosqlite:///:memory:",
    )
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        create_llm_client(settings)


def test_build_user_prompt_basic() -> None:
    prompt = _build_user_prompt("+ added line")
    assert "added line" in prompt
    assert "Review the following code diff" in prompt


def test_build_user_prompt_with_instructions() -> None:
    prompt = _build_user_prompt("diff content", custom_instructions="Check for XSS")
    assert "Check for XSS" in prompt
    assert "diff content" in prompt


def test_system_prompt_contains_json_structure() -> None:
    assert "summary" in SYSTEM_PROMPT
    assert "score" in SYSTEM_PROMPT
    assert "comments" in SYSTEM_PROMPT
    assert "severity" in SYSTEM_PROMPT


def test_review_comment_dataclass() -> None:
    comment = ReviewComment(
        file_path="test.py",
        line_number=42,
        severity="error",
        category="bugs",
        body="Null pointer dereference",
        suggestion="Add null check",
    )
    assert comment.file_path == "test.py"
    assert comment.suggestion == "Add null check"
