"""Team Supervisor Agent.

Acts as the central LangGraph coordinator: initializes the workflow, decides
which specialized agent runs next using deterministic state checks (zero extra
LLM calls), collects intermediate findings into a coordinated brief, and
ensures the final Markdown report is generated before terminating.
"""

from __future__ import annotations

from typing import Any

from backend.app.graph.state import PortfolioState


def _build_writer_brief(state: PortfolioState) -> dict[str, Any]:
    """Assemble coordinated portfolio metrics and market findings for the writer."""
    metadata = state.get("portfolio_metadata", {})
    analysis = state.get("portfolio_analysis", {})
    research = state.get("market_research", {})

    return {
        "portfolio_name": metadata.get("portfolio_name", "Investment Portfolio"),
        "is_sample_data": metadata.get("is_sample_data", False),
        "currency": metadata.get("currency", "USD"),
        "data_disclaimer": metadata.get("data_disclaimer", ""),
        "total_invested": analysis.get("total_invested", 0.0),
        "asset_count": analysis.get("asset_count", 0),
        "sector_count": analysis.get("sector_count", 0),
        "assets": analysis.get("assets", []),
        "sector_allocation": analysis.get("sector_allocation", []),
        "top_holding": analysis.get("top_holding", {}),
        "top_sector": analysis.get("top_sector", {}),
        "purchase_date_range": analysis.get("purchase_date_range", {}),
        "risk_flags": analysis.get("risk_flags", []),
        "diversification_summary": analysis.get("diversification_summary", ""),
        "market_status": research.get("status", "unavailable"),
        "search_query": research.get("query", ""),
        "market_summary": research.get("tavily_answer", ""),
        "market_results": research.get("results", []),
        "source_urls": research.get("source_urls", []),
        "market_error": research.get("error_message", ""),
    }


def team_supervisor_node(state: PortfolioState) -> dict[str, Any]:
    """Coordinate workflow stages and route between specialized agents."""
    notes = list(state.get("supervisor_notes", []))

    if state.get("error"):
        notes.append(f"Supervisor: halting workflow due to error -> {state['error']}")
        return {
            "workflow_stage": "failed",
            "next_agent": "END",
            "supervisor_notes": notes,
            "agent_history": ["Team Supervisor (Halted)"],
        }

    if "portfolio_analysis" not in state:
        notes.append("Supervisor: initialized workflow; dispatching Read Portfolio Agent.")
        return {
            "workflow_stage": "reading_portfolio",
            "next_agent": "read_portfolio_agent",
            "supervisor_notes": notes,
            "agent_history": ["Team Supervisor (Init)"],
        }

    if "market_research" not in state:
        analysis = state["portfolio_analysis"]
        notes.append(
            f"Supervisor: collected portfolio metrics "
            f"({analysis.get('asset_count', 0)} assets, "
            f"${analysis.get('total_invested', 0):,.2f} total invested); "
            "dispatching Search Agent."
        )
        return {
            "workflow_stage": "researching_market",
            "next_agent": "search_agent",
            "supervisor_notes": notes,
            "agent_history": ["Team Supervisor (Dispatch Search)"],
        }

    if "report_path" not in state:
        research = state["market_research"]
        writer_brief = _build_writer_brief(state)
        notes.append(
            f"Supervisor: collected market research (status={research.get('status')}, "
            f"sources={len(research.get('source_urls', []))}); "
            "prepared coordinated brief for Document Writer Agent."
        )
        return {
            "workflow_stage": "writing_report",
            "next_agent": "document_writer_agent",
            "writer_brief": writer_brief,
            "supervisor_notes": notes,
            "agent_history": ["Team Supervisor (Coordinate Results)"],
        }

    notes.append(
        f"Supervisor: verified final report at '{state.get('report_path')}'; terminating workflow."
    )
    return {
        "workflow_stage": "completed",
        "next_agent": "END",
        "supervisor_notes": notes,
        "agent_history": ["Team Supervisor (Complete)"],
    }


def route_from_supervisor(state: PortfolioState) -> str:
    """Conditional edge router reading the next agent chosen by the Team Supervisor."""
    return state.get("next_agent", "END")
