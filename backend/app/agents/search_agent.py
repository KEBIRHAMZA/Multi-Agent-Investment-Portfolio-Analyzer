"""Search Agent.

Uses the Tavily Search API to retrieve relevant market news and sector trends
for the portfolio in a single bounded search request.
"""

from __future__ import annotations

from typing import Any

from backend.app.graph.state import PortfolioState
from backend.app.tools.search_tools import build_market_search_query, run_market_search


def search_node(state: PortfolioState) -> dict[str, Any]:
    """Retrieve summarized market news and source URLs via Tavily Search."""
    portfolio_analysis = state.get("portfolio_analysis", {})
    query = build_market_search_query(portfolio_analysis)

    try:
        research = run_market_search(query)
        return {
            "search_query": query,
            "market_research": research,
            "agent_history": ["Search Agent"],
        }
    except Exception as exc:
        # Handle missing API keys or transient network/Tavily errors gracefully
        # without fabricating market data.
        return {
            "search_query": query,
            "market_research": {
                "status": "unavailable",
                "query": query,
                "tavily_answer": "",
                "results": [],
                "source_urls": [],
                "result_count": 0,
                "error_message": str(exc),
            },
            "agent_history": ["Search Agent (Fallback: Search Unavailable)"],
        }
