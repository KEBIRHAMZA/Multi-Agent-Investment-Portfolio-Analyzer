"""Shared LangGraph state definition for agent collaboration."""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict


class PortfolioState(TypedDict, total=False):
    """Shared state passed across all four agents in the LangGraph workflow."""

    # Input and output configuration
    portfolio_path: str
    reports_dir: str

    # Team Supervisor tracking
    workflow_stage: str
    next_agent: str
    supervisor_notes: list[str]
    agent_history: Annotated[list[str], operator.add]

    # Read Portfolio Agent outputs (pure deterministic Python analysis)
    portfolio_metadata: dict[str, Any]
    portfolio_analysis: dict[str, Any]

    # Search Agent outputs (Tavily web search results & URLs)
    search_query: str
    market_research: dict[str, Any]

    # Coordinated summary assembled by Team Supervisor for Document Writer
    writer_brief: dict[str, Any]

    # Document Writer Agent outputs (Gemini Markdown report + file path)
    report_markdown: str
    report_path: str

    # Error state if any required step fails
    error: str
