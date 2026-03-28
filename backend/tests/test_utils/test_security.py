"""Tests for the security module."""

from __future__ import annotations

from datetime import timedelta

import pytest
from fastapi import HTTPException

from app.core.config import Settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    verify_webhook_signature,
)


@pytest.fixture
def settings() -> Settings:
    return Settings(
        app_secret_key="test-secret",
        database_url="sqlite+aiosqlite:///:memory:",
    )


def test_create_and_decode_token(settings: Settings) -> None:
    token = create_access_token(
        data={"sub": "1", "username": "test"},
        settings=settings,
    )
    payload = decode_access_token(token, settings)
    assert payload["sub"] == "1"
    assert payload["username"] == "test"


def test_decode_expired_token(settings: Settings) -> None:
    token = create_access_token(
        data={"sub": "1"},
        settings=settings,
        expires_delta=timedelta(seconds=-10),
    )
    with pytest.raises(HTTPException) as exc_info:
        decode_access_token(token, settings)
    assert exc_info.value.status_code == 401
    assert "expired" in exc_info.value.detail.lower()


def test_decode_invalid_token(settings: Settings) -> None:
    with pytest.raises(HTTPException) as exc_info:
        decode_access_token("invalid.token.here", settings)
    assert exc_info.value.status_code == 401


def test_verify_webhook_signature_valid() -> None:
    secret = "my-secret"
    payload = b'{"action": "opened"}'
    import hashlib, hmac
    sig = "sha256=" + hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    assert verify_webhook_signature(payload, sig, secret) is True


def test_verify_webhook_signature_invalid() -> None:
    assert verify_webhook_signature(b"payload", "sha256=wrong", "secret") is False


def test_verify_webhook_signature_empty() -> None:
    assert verify_webhook_signature(b"", "sha256=wrong", "secret") is False
