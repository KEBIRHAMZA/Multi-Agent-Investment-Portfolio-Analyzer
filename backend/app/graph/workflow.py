"""LangGraph multi-agent orchestration for the Investment Portfolio Analyzer."""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph

from backend.app.agents import (
    document_writer_node,
    read_portfolio_node,
    route_from_supervisor,
    search_node,
    team_supervisor_node,
)
from backend.app.config.settings import get_settings
from backend.app.graph.state import PortfolioState


def build_portfolio_graph():
    """Construct and compile the 4-agent LangGraph StateGraph."""
    graph = StateGraph(PortfolioState)

    # Register the four required agents as graph nodes.
    graph.add_node("team_supervisor", team_supervisor_node)
    graph.add_node("read_portfolio_agent", read_portfolio_node)
    graph.add_node("search_agent", search_node)
    graph.add_node("document_writer_agent", document_writer_node)

    # Start at the Team Supervisor.
    graph.add_edge(START, "team_supervisor")

    # Supervisor routes dynamically based on shared state.
    graph.add_conditional_edges(
        "team_supervisor",
        route_from_supervisor,
        {
            "read_portfolio_agent": "read_portfolio_agent",
            "search_agent": "search_agent",
            "document_writer_agent": "document_writer_agent",
            "END": END,
        },
    )

    # Every worker agent reports back to the Team Supervisor.
    graph.add_edge("read_portfolio_agent", "team_supervisor")
    graph.add_edge("search_agent", "team_supervisor")
    graph.add_edge("document_writer_agent", "team_supervisor")

    return graph.compile()


def run_portfolio_analysis(
    portfolio_path: str | None = None,
    reports_dir: str | None = None,
) -> dict[str, Any]:
    """Execute the multi-agent workflow and return the final graph state."""
    settings = get_settings()
    app = build_portfolio_graph()

    initial_state: PortfolioState = {
        "portfolio_path": str(portfolio_path or settings.default_portfolio_path),
        "reports_dir": str(reports_dir or settings.default_reports_dir),
        "supervisor_notes": [],
        "agent_history": [],
    }

    return app.invoke(initial_state)
