"""Read Portfolio Agent.

Reads the JSON portfolio file and performs all allocation, sector breakdown,
and basic concentration/diversification risk calculations strictly in Python.
"""

from __future__ import annotations

from typing import Any

from backend.app.config.settings import get_settings
from backend.app.graph.state import PortfolioState
from backend.app.tools.portfolio_tools import analyze_portfolio_metrics, load_portfolio_json


def read_portfolio_node(state: PortfolioState) -> dict[str, Any]:
    """Load portfolio JSON and compute deterministic portfolio metrics."""
    settings = get_settings()
    portfolio_path = state.get("portfolio_path") or str(settings.default_portfolio_path)

    try:
        metadata, assets = load_portfolio_json(portfolio_path)
        analysis = analyze_portfolio_metrics(assets)
    except Exception as exc:
        return {
            "error": f"Read Portfolio Agent failed: {exc}",
            "agent_history": ["Read Portfolio Agent (Error)"],
        }

    return {
        "portfolio_metadata": metadata,
        "portfolio_analysis": analysis,
        "agent_history": ["Read Portfolio Agent"],
    }
