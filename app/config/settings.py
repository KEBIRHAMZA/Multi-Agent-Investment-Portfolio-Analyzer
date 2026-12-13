"""Application settings and shared Gemini LLM factory.

Centralizes environment variable loading and keeps a single shared Gemini model
configuration to minimize token overhead and initialization duplication.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

# Load .env from project root if present without overriding real environment variables.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings loaded from environment variables."""

    google_api_key: str
    tavily_api_key: str
    gemini_model: str
    gemini_temperature: float
    tavily_max_results: int
    default_portfolio_path: Path
    default_reports_dir: Path


def _parse_int(value: str | None, default: int, minimum: int = 1) -> int:
    """Parse a positive integer from an environment string with safe fallback."""
    if not value:
        return default
    try:
        parsed = int(value)
        return max(parsed, minimum)
    except ValueError:
        return default


def get_settings() -> Settings:
    """Return current application settings from environment variables."""
    return Settings(
        google_api_key=os.getenv("GOOGLE_API_KEY", "").strip(),
        tavily_api_key=os.getenv("TAVILY_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash",
        gemini_temperature=0.2,
        tavily_max_results=_parse_int(os.getenv("TAVILY_MAX_RESULTS"), default=4, minimum=1),
        default_portfolio_path=PROJECT_ROOT / "data" / "portfolio.json",
        default_reports_dir=PROJECT_ROOT / "reports",
    )


@lru_cache(maxsize=1)
def get_llm(model_name: str | None = None, temperature: float | None = None) -> ChatGoogleGenerativeAI:
    """Create and cache a single shared ChatGoogleGenerativeAI instance.

    Raises:
        ValueError: If GOOGLE_API_KEY is missing.
    """
    settings = get_settings()
    if not settings.google_api_key:
        raise ValueError(
            "Missing GOOGLE_API_KEY. Set it in your environment or .env file before running."
        )

    chosen_model = model_name or settings.gemini_model
    chosen_temp = settings.gemini_temperature if temperature is None else temperature

    return ChatGoogleGenerativeAI(
        model=chosen_model,
        google_api_key=settings.google_api_key,
        temperature=chosen_temp,
    )
