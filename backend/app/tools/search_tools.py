"""Tavily Search tool integration for financial market research.

Designed to minimize API usage by building one consolidated query from the
portfolio's assets and sectors, capping search results, and returning concise
summaries with source URLs.
"""

from __future__ import annotations

import json
from typing import Any

from langchain_tavily import TavilySearch

from backend.app.config.settings import get_settings


def build_market_search_query(portfolio_analysis: dict[str, Any]) -> str:
    """Build a single consolidated market query from portfolio symbols and sectors."""
    assets = portfolio_analysis.get("assets", [])
    sectors = portfolio_analysis.get("sector_allocation", [])

    top_symbols = [asset["symbol"] for asset in assets[:6]]
    top_sectors = [sector["sector"] for sector in sectors[:4]]

    symbols_part = " ".join(top_symbols)
    sectors_part = ", ".join(top_sectors)
    return (
        f"latest stock market news outlook trends for {symbols_part} "
        f"and {sectors_part} sectors"
    ).strip()


def _normalize_tavily_response(raw_response: Any) -> tuple[str, list[dict[str, str]]]:
    """Extract a concise answer and normalized result items from Tavily output."""
    parsed: Any = raw_response
    if isinstance(raw_response, str):
        try:
            parsed = json.loads(raw_response)
        except json.JSONDecodeError:
            return raw_response.strip(), []

    if isinstance(parsed, dict):
        answer = str(parsed.get("answer") or "").strip()
        raw_results = parsed.get("results", [])
    elif isinstance(parsed, list):
        answer = ""
        raw_results = parsed
    else:
        return str(parsed), []

    normalized_results: list[dict[str, str]] = []
    for item in raw_results:
        if not isinstance(item, dict):
            continue
        url = str(item.get("url") or "").strip()
        title = str(item.get("title") or "Untitled Source").strip()
        content = str(item.get("content") or "").strip()
        # Trim very long snippets to save tokens in the downstream Document Writer call.
        if len(content) > 450:
            content = content[:447].rstrip() + "..."
        if url or content:
            normalized_results.append(
                {
                    "title": title,
                    "url": url,
                    "snippet": content,
                }
            )

    return answer, normalized_results


def run_market_search(query: str, max_results: int | None = None) -> dict[str, Any]:
    """Execute a single bounded Tavily search and return structured results and URLs."""
    settings = get_settings()
    if not settings.tavily_api_key:
        raise ValueError(
            "Missing TAVILY_API_KEY. Set it in your environment or .env file."
        )

    result_limit = max_results if max_results is not None else settings.tavily_max_results

    search_tool = TavilySearch(
        max_results=result_limit,
        topic="finance",
        search_depth="basic",
        include_answer=True,
        include_raw_content=False,
    )

    raw_response = search_tool.invoke({"query": query})
    answer, results = _normalize_tavily_response(raw_response)

    # Extract deduplicated source URLs in result order.
    source_urls: list[str] = []
    seen_urls: set[str] = set()
    for item in results:
        url = item.get("url", "")
        if url and url not in seen_urls:
            seen_urls.add(url)
            source_urls.append(url)

    return {
        "status": "ok",
        "query": query,
        "tavily_answer": answer,
        "results": results,
        "source_urls": source_urls,
        "result_count": len(results),
    }
