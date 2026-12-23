"""Document Writer Agent.

Uses the shared Google Gemini model to generate a structured Markdown investment
analysis report from the coordinated portfolio calculations and Tavily research,
and saves the report inside the reports/ directory.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from backend.app.config.settings import get_llm, get_settings
from backend.app.graph.state import PortfolioState

SYSTEM_PROMPT = """You are an academic Financial Portfolio Analyst writing a clear, objective Markdown investment report.

Strict Accuracy & Attribution Rules:
1. Never invent, extrapolate, or guess live stock prices, current market valuations, percentage returns, or financial metrics not present in the provided data.
2. Never promise or claim guaranteed investment returns. Include a brief educational disclaimer.
3. Explicitly distinguish between the three information sources across the report:
   - Actual Portfolio Calculations (computed deterministically in Python from the input JSON)
   - Retrieved Market Information (from Tavily web search snippets & URLs)
   - AI-Generated Analysis & Recommendations (your synthesis based on the two sources above)
4. If live market research is marked "unavailable", state that clearly and do NOT fabricate news or URLs.
5. Keep explanations clear, structured, and concise.

Required Report Structure (use these exact 7 numbered Markdown headings):
## 1. Introduction on Market Landscape
## 2. Portfolio Overview
## 3. Investment Strategy
## 4. Performance Analysis
## 5. Recommendations
## 6. Conclusion
## 7. References

Formatting Guidance:
- In Section 2 (Portfolio Overview), include clean Markdown tables for Asset Holdings and Sector Allocation using the exact numbers from the provided JSON.
- In Section 4 (Performance Analysis), clearly explain that only historical purchase cost basis is stored in the input JSON (not real-time market prices), so gain/loss cannot be computed without live price feeds; evaluate cost-basis concentration, sector balance, and risk flags instead.
- In Section 7 (References), list the exact source URLs returned by Tavily Search (or explicitly note if search was unavailable) plus the input JSON filename.
"""


def _extract_text_content(content: Any) -> str:
    """Normalize LangChain AIMessage content (string or content-part list) to str."""
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and item.get("text"):
                parts.append(str(item["text"]))
        return "\n".join(parts).strip()
    return str(content).strip()


def _build_user_prompt(writer_brief: dict[str, Any]) -> str:
    """Build a compact, structured prompt containing only verified state data."""
    payload = json.dumps(writer_brief, indent=2)
    return (
        "Generate the complete investment portfolio analysis report in Markdown using ONLY "
        "the verified coordinated brief below.\n\n"
        f"```json\n{payload}\n```"
    )


def document_writer_node(state: PortfolioState) -> dict[str, Any]:
    """Generate the Markdown report using Gemini and save it to reports/."""
    settings = get_settings()
    reports_dir = Path(state.get("reports_dir") or settings.default_reports_dir)
    writer_brief = state.get("writer_brief") or {}

    if not writer_brief:
        return {
            "error": "Document Writer Agent failed: missing coordinated writer_brief from Supervisor.",
            "agent_history": ["Document Writer Agent (Error)"],
        }

    try:
        llm = get_llm()
        response = llm.invoke(
            [
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(content=_build_user_prompt(writer_brief)),
            ]
        )
        body_markdown = _extract_text_content(response.content)
        if not body_markdown:
            raise ValueError("Gemini returned an empty report body.")
    except Exception as exc:
        return {
            "error": f"Document Writer Agent failed during Gemini report generation: {exc}",
            "agent_history": ["Document Writer Agent (Error)"],
        }

    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    portfolio_name = writer_brief.get("portfolio_name", "Investment Portfolio")
    is_sample = writer_brief.get("is_sample_data", False)
    sample_note = "Sample Academic Data" if is_sample else "User Portfolio Data"

    header = (
        f"# Investment Portfolio Analysis Report: {portfolio_name}\n\n"
        f"> **Generated:** {generated_at}  \n"
        f"> **Data Classification:** {sample_note}  \n"
        f"> **Disclaimer:** Educational academic analysis only; not financial advice or a guarantee of returns.\n\n"
    )
    full_markdown = header + body_markdown + "\n"

    reports_dir.mkdir(parents=True, exist_ok=True)
    timestamp_slug = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    report_file = reports_dir / f"portfolio_report_{timestamp_slug}.md"
    report_file.write_text(full_markdown, encoding="utf-8")

    return {
        "report_markdown": full_markdown,
        "report_path": str(report_file),
        "agent_history": ["Document Writer Agent"],
    }
