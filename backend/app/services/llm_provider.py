"""LLM integration layer supporting OpenAI and Anthropic."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import anthropic
import openai
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import LLMProvider, Settings, get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LLMResponse:
    """Structured response from an LLM review."""

    content: str
    model: str
    provider: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int

    @property
    def token_usage(self) -> int:
        return self.total_tokens


@dataclass(frozen=True)
class ReviewComment:
    """A single review comment extracted from LLM output."""

    file_path: str
    line_number: int | None
    severity: str
    category: str
    body: str
    suggestion: str | None = None


@dataclass(frozen=True)
class ReviewResult:
    """Full review result from LLM analysis."""

    summary: str
    score: float
    comments: list[ReviewComment]
    llm_response: LLMResponse


# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are an expert code reviewer. Analyze the provided code diff and produce a thorough review.

Your response MUST be valid JSON with this exact structure:
{
  "summary": "A concise 2-3 sentence summary of the overall changes and their quality.",
  "score": <float 0.0 to 10.0>,
  "comments": [
    {
      "file_path": "path/to/file.py",
      "line_number": <int or null>,
      "severity": "info|warning|error|critical",
      "category": "security|performance|style|bugs|best_practices|documentation",
      "body": "Description of the issue or suggestion.",
      "suggestion": "Optional code suggestion or null"
    }
  ]
}

Guidelines:
- Focus on meaningful issues: bugs, security vulnerabilities, performance problems, and code quality.
- Use severity levels appropriately: critical for security/data-loss risks, error for bugs, warning for potential issues, info for style/minor suggestions.
- Keep comments actionable and specific with line numbers when possible.
- Provide code suggestions where appropriate.
- Do not flag trivially obvious or stylistic-only issues unless they impact readability significantly.
- Be constructive and professional in tone."""


def _build_user_prompt(diff_text: str, custom_instructions: str | None = None) -> str:
    """Build the user prompt with the diff and optional custom instructions."""
    parts = ["Review the following code diff:\n"]
    if custom_instructions:
        parts.append(f"Additional review instructions:\n{custom_instructions}\n")
    parts.append(f"```diff\n{diff_text}\n```")
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Abstract base
# ---------------------------------------------------------------------------

class BaseLLMClient(ABC):
    """Base class for LLM provider clients."""

    @abstractmethod
    async def review(
        self,
        diff_text: str,
        custom_instructions: str | None = None,
    ) -> LLMResponse:
        """Send a diff for review and return the raw LLM response."""
        ...


# ---------------------------------------------------------------------------
# OpenAI
# ---------------------------------------------------------------------------

class OpenAIClient(BaseLLMClient):
    """OpenAI / GPT client."""

    def __init__(self, api_key: str, model: str = "gpt-4o") -> None:
        self._client = openai.AsyncOpenAI(api_key=api_key)
        self._model = model

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=30))
    async def review(
        self,
        diff_text: str,
        custom_instructions: str | None = None,
    ) -> LLMResponse:
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": _build_user_prompt(diff_text, custom_instructions)},
            ],
            temperature=0.2,
            response_format={"type": "json_object"},
        )
        choice = response.choices[0]
        usage = response.usage
        return LLMResponse(
            content=choice.message.content or "{}",
            model=self._model,
            provider="openai",
            prompt_tokens=usage.prompt_tokens if usage else 0,
            completion_tokens=usage.completion_tokens if usage else 0,
            total_tokens=usage.total_tokens if usage else 0,
        )


# ---------------------------------------------------------------------------
# Anthropic
# ---------------------------------------------------------------------------

class AnthropicClient(BaseLLMClient):
    """Anthropic / Claude client."""

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514") -> None:
        self._client = anthropic.AsyncAnthropic(api_key=api_key)
        self._model = model

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=30))
    async def review(
        self,
        diff_text: str,
        custom_instructions: str | None = None,
    ) -> LLMResponse:
        response = await self._client.messages.create(
            model=self._model,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[
                {"role": "user", "content": _build_user_prompt(diff_text, custom_instructions)},
            ],
            temperature=0.2,
        )
        content = response.content[0].text if response.content else "{}"
        return LLMResponse(
            content=content,
            model=self._model,
            provider="anthropic",
            prompt_tokens=response.usage.input_tokens,
            completion_tokens=response.usage.output_tokens,
            total_tokens=response.usage.input_tokens + response.usage.output_tokens,
        )


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

def create_llm_client(settings: Settings | None = None) -> BaseLLMClient:
    """Create an LLM client based on the configured provider."""
    _settings = settings or get_settings()
    if _settings.llm_provider == LLMProvider.OPENAI:
        if not _settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when using OpenAI provider")
        return OpenAIClient(api_key=_settings.openai_api_key, model=_settings.openai_model)
    elif _settings.llm_provider == LLMProvider.ANTHROPIC:
        if not _settings.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is required when using Anthropic provider")
        return AnthropicClient(api_key=_settings.anthropic_api_key, model=_settings.anthropic_model)
    else:
        raise ValueError(f"Unsupported LLM provider: {_settings.llm_provider}")


# ---------------------------------------------------------------------------
# Response parser
# ---------------------------------------------------------------------------

def parse_review_response(llm_response: LLMResponse) -> ReviewResult:
    """Parse the JSON LLM response into a structured ReviewResult."""
    try:
        data = json.loads(llm_response.content)
    except json.JSONDecodeError:
        logger.error("Failed to parse LLM response as JSON", content=llm_response.content[:500])
        return ReviewResult(
            summary="Failed to parse review response.",
            score=0.0,
            comments=[],
            llm_response=llm_response,
        )

    comments = []
    for c in data.get("comments", []):
        comments.append(
            ReviewComment(
                file_path=c.get("file_path", "unknown"),
                line_number=c.get("line_number"),
                severity=c.get("severity", "info"),
                category=c.get("category", "best_practices"),
                body=c.get("body", ""),
                suggestion=c.get("suggestion"),
            )
        )

    return ReviewResult(
        summary=data.get("summary", "No summary provided."),
        score=float(data.get("score", 0.0)),
        comments=comments,
        llm_response=llm_response,
    )
