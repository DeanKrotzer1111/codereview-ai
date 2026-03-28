"""Tests for application configuration."""

from __future__ import annotations

import pytest

from app.core.config import Environment, LLMProvider, Settings


def test_default_settings() -> None:
    settings = Settings(database_url="sqlite+aiosqlite:///:memory:")
    assert settings.app_env == Environment.DEVELOPMENT
    assert settings.app_port == 8000
    assert settings.llm_provider == LLMProvider.ANTHROPIC


def test_is_development() -> None:
    settings = Settings(
        app_env=Environment.DEVELOPMENT,
        database_url="sqlite+aiosqlite:///:memory:",
    )
    assert settings.is_development is True
    assert settings.is_testing is False


def test_is_testing() -> None:
    settings = Settings(
        app_env=Environment.TESTING,
        database_url="sqlite+aiosqlite:///:memory:",
    )
    assert settings.is_testing is True
    assert settings.is_development is False


def test_cors_origins_development() -> None:
    settings = Settings(
        app_env=Environment.DEVELOPMENT,
        database_url="sqlite+aiosqlite:///:memory:",
    )
    origins = settings.get_cors_origins()
    assert "http://localhost:5173" in origins
    assert "http://localhost:3000" in origins


def test_cors_origins_production() -> None:
    settings = Settings(
        app_env=Environment.PRODUCTION,
        frontend_url="https://app.example.com",
        database_url="sqlite+aiosqlite:///:memory:",
    )
    origins = settings.get_cors_origins()
    assert "https://app.example.com" in origins
    assert "http://localhost:3000" not in origins


def test_database_url_validation() -> None:
    with pytest.raises(Exception):
        Settings(database_url="")


def test_github_private_key_missing_file() -> None:
    settings = Settings(
        github_app_private_key_path="/nonexistent/path.pem",
        database_url="sqlite+aiosqlite:///:memory:",
    )
    assert settings.github_private_key is None


def test_github_private_key_no_path() -> None:
    settings = Settings(
        github_app_private_key_path="",
        database_url="sqlite+aiosqlite:///:memory:",
    )
    assert settings.github_private_key is None
