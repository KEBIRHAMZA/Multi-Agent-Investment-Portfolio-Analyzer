"""Entry point for the Multi-Agent Investment Portfolio Analyzer."""

from __future__ import annotations

import argparse
import sys

from backend.app.config.settings import get_settings
from backend.app.graph.workflow import run_portfolio_analysis


def _parse_args() -> argparse.Namespace:
    """Parse optional CLI arguments for portfolio path and output directory."""
    parser = argparse.ArgumentParser(
        description="Analyze an investment portfolio JSON using a 4-agent LangGraph system."
    )
    parser.add_argument(
        "-p",
        "--portfolio",
        type=str,
        default=None,
        help="Path to the portfolio JSON file (default: data/portfolio.json).",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        type=str,
        default=None,
        help="Directory where the Markdown report will be saved (default: reports/).",
    )
    return parser.parse_args()


def _validate_api_keys() -> bool:
    """Verify required API keys are configured and print friendly guidance if missing."""
    settings = get_settings()
    missing: list[str] = []

    if not settings.google_api_key:
        missing.append("GOOGLE_API_KEY")
    if not settings.tavily_api_key:
        missing.append("TAVILY_API_KEY")

    if not missing:
        return True

    print("Configuration Error: Missing required environment variable(s):")
    for key in missing:
        print(f"  - {key}")
    print("\nPlease copy '.env.example' to '.env' and set your API keys before running:")
    print("  cp .env.example .env   (or create .env manually on Windows)")
    return False


def main() -> int:
    """Run the multi-agent portfolio analysis workflow."""
    args = _parse_args()

    print("=== Multi-Agent Investment Portfolio Analyzer (LangGraph) ===")
    if not _validate_api_keys():
        return 1

    settings = get_settings()
    portfolio_path = args.portfolio or str(settings.default_portfolio_path)
    reports_dir = args.output_dir or str(settings.default_reports_dir)

    print(f"Portfolio input : {portfolio_path}")
    print(f"Gemini model    : {settings.gemini_model}")
    print(f"Reports folder  : {reports_dir}\n")
    print("Running LangGraph workflow...")

    final_state = run_portfolio_analysis(
        portfolio_path=portfolio_path,
        reports_dir=reports_dir,
    )

    print("\n--- Supervisor Execution Log ---")
    for note in final_state.get("supervisor_notes", []):
        print(f"  * {note}")

    print("\n--- Agent Collaboration Sequence ---")
    print("  " + " -> ".join(final_state.get("agent_history", [])))

    if final_state.get("error"):
        print(f"\nWorkflow failed: {final_state['error']}")
        return 1

    analysis = final_state.get("portfolio_analysis", {})
    research = final_state.get("market_research", {})

    print("\n--- Summary ---")
    print(f"  Total Invested : ${analysis.get('total_invested', 0.0):,.2f}")
    print(f"  Assets / Sectors: {analysis.get('asset_count', 0)} / {analysis.get('sector_count', 0)}")
    print(f"  Market Sources : {research.get('result_count', 0)} ({research.get('status', 'unknown')})")
    print(f"  Report Saved   : {final_state.get('report_path')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
