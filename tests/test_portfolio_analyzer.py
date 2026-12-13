"""Unit and integration tests for the Multi-Agent Investment Portfolio Analyzer."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app.config.settings import get_llm, get_settings
from app.graph.workflow import run_portfolio_analysis
from app.tools.portfolio_tools import analyze_portfolio_metrics, load_portfolio_json
from app.tools.search_tools import _normalize_tavily_response, build_market_search_query
import main as cli_main

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_PORTFOLIO = PROJECT_ROOT / "data" / "portfolio.json"


class TestPortfolioTools(unittest.TestCase):
    """Verify deterministic portfolio JSON parsing and financial calculations."""

    def test_load_and_analyze_sample_portfolio(self) -> None:
        metadata, assets = load_portfolio_json(SAMPLE_PORTFOLIO)
        self.assertTrue(metadata["is_sample_data"])
        self.assertEqual(len(assets), 6)

        analysis = analyze_portfolio_metrics(assets)
        self.assertEqual(analysis["total_invested"], 11783.0)
        self.assertEqual(analysis["asset_count"], 6)
        self.assertEqual(analysis["sector_count"], 5)
        self.assertEqual(analysis["top_sector"]["sector"], "Technology")
        # AAPL (2625) + MSFT (2460) = 5085 / 11783 = 43.16% -> triggers sector concentration flag
        self.assertTrue(
            any("Sector concentration risk" in flag for flag in analysis["risk_flags"]),
            f"Expected sector concentration risk flag, got: {analysis['risk_flags']}",
        )
        # Verify weights sum to ~100%
        total_pct = sum(asset["allocation_pct"] for asset in analysis["assets"])
        self.assertAlmostEqual(total_pct, 100.0, delta=0.1)

    def test_load_flat_list_portfolio(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            custom_file = Path(tmpdir) / "flat.json"
            custom_file.write_text(
                json.dumps(
                    [
                        {
                            "symbol": "vti",
                            "sector": "Broad Market ETF",
                            "quantity": 10,
                            "purchase_price": 250.0,
                            "total_invested": 2500.0,
                            "purchase_date": "2024-01-10",
                        }
                    ]
                ),
                encoding="utf-8",
            )
            metadata, assets = load_portfolio_json(custom_file)
            self.assertEqual(metadata["portfolio_name"], "Investment Portfolio")
            self.assertEqual(assets[0]["symbol"], "VTI")
            analysis = analyze_portfolio_metrics(assets)
            self.assertEqual(analysis["total_invested"], 2500.0)
            self.assertEqual(analysis["assets"][0]["allocation_pct"], 100.0)

    def test_missing_portfolio_file_raises(self) -> None:
        with self.assertRaises(FileNotFoundError):
            load_portfolio_json(PROJECT_ROOT / "data" / "does_not_exist.json")


class TestSearchTools(unittest.TestCase):
    """Verify single-query construction and Tavily response normalization."""

    def test_build_query_and_normalize_response(self) -> None:
        _, assets = load_portfolio_json(SAMPLE_PORTFOLIO)
        analysis = analyze_portfolio_metrics(assets)
        query = build_market_search_query(analysis)

        self.assertIn("AAPL", query)
        self.assertIn("Technology", query)

        sample_tavily = {
            "answer": "Large-cap tech and defensive sectors saw mixed quarterly trends.",
            "results": [
                {
                    "title": "Market Wrap",
                    "url": "https://example.com/market-wrap",
                    "content": "Technology and healthcare remained resilient.",
                },
                {
                    "title": "Duplicate URL",
                    "url": "https://example.com/market-wrap",
                    "content": "Second snippet with same URL.",
                },
            ],
        }
        answer, results = _normalize_tavily_response(sample_tavily)
        self.assertIn("Large-cap tech", answer)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["url"], "https://example.com/market-wrap")


class TestLangGraphWorkflow(unittest.TestCase):
    """Verify full 4-agent LangGraph orchestration and error handling."""

    def _mock_llm_response(self) -> SimpleNamespace:
        return SimpleNamespace(
            content=(
                "## 1. Introduction on Market Landscape\nSample market overview.\n\n"
                "## 2. Portfolio Overview\nTotal invested: $11,783.00 across 6 assets.\n\n"
                "## 3. Investment Strategy\nDiversified multi-sector cost-basis allocation.\n\n"
                "## 4. Performance Analysis\nHistorical cost basis only; Technology is 43.16%.\n\n"
                "## 5. Recommendations\nMonitor Technology concentration.\n\n"
                "## 6. Conclusion\nEducational summary.\n\n"
                "## 7. References\n- https://example.com/finance-news\n"
            )
        )

    def test_full_supervisor_orchestration_and_report_creation(self) -> None:
        mock_search_payload = {
            "status": "ok",
            "query": "sample query",
            "tavily_answer": "Equity sectors experienced steady institutional flows.",
            "results": [
                {
                    "title": "Sector Outlook",
                    "url": "https://example.com/finance-news",
                    "snippet": "Tech and healthcare earnings remain in focus.",
                }
            ],
            "source_urls": ["https://example.com/finance-news"],
            "result_count": 1,
        }

        class FakeLLM:
            def __init__(self, reply: SimpleNamespace) -> None:
                self._reply = reply
                self.calls = 0

            def invoke(self, _messages):
                self.calls += 1
                return self._reply

        fake_llm = FakeLLM(self._mock_llm_response())

        with tempfile.TemporaryDirectory() as tmpdir:
            with (
                patch("app.agents.search_agent.run_market_search", return_value=mock_search_payload),
                patch("app.agents.document_writer_agent.get_llm", return_value=fake_llm),
            ):
                final_state = run_portfolio_analysis(
                    portfolio_path=str(SAMPLE_PORTFOLIO),
                    reports_dir=tmpdir,
                )

            self.assertEqual(final_state.get("workflow_stage"), "completed")
            self.assertIsNone(final_state.get("error"))
            self.assertEqual(fake_llm.calls, 1)
            self.assertEqual(
                final_state.get("agent_history"),
                [
                    "Team Supervisor (Init)",
                    "Read Portfolio Agent",
                    "Team Supervisor (Dispatch Search)",
                    "Search Agent",
                    "Team Supervisor (Coordinate Results)",
                    "Document Writer Agent",
                    "Team Supervisor (Complete)",
                ],
            )
            self.assertIn("writer_brief", final_state)
            report_path = Path(final_state["report_path"])
            self.assertTrue(report_path.exists())
            content = report_path.read_text(encoding="utf-8")
            self.assertIn("## 1. Introduction on Market Landscape", content)
            self.assertIn("## 7. References", content)
            self.assertIn("https://example.com/finance-news", content)

    def test_graceful_tavily_failure_still_completes(self) -> None:
        class FakeLLM:
            def invoke(self, _messages):
                return SimpleNamespace(
                    content=(
                        "## 1. Introduction on Market Landscape\nLive search unavailable.\n\n"
                        "## 2. Portfolio Overview\nCalculated from JSON.\n\n"
                        "## 3. Investment Strategy\nMulti-sector.\n\n"
                        "## 4. Performance Analysis\nCost basis only.\n\n"
                        "## 5. Recommendations\nRe-run when search is available.\n\n"
                        "## 6. Conclusion\nSummary.\n\n"
                        "## 7. References\n- data/portfolio.json (Tavily search unavailable)\n"
                    )
                )

        with tempfile.TemporaryDirectory() as tmpdir:
            with (
                patch(
                    "app.agents.search_agent.run_market_search",
                    side_effect=RuntimeError("Simulated network timeout"),
                ),
                patch("app.agents.document_writer_agent.get_llm", return_value=FakeLLM()),
            ):
                final_state = run_portfolio_analysis(
                    portfolio_path=str(SAMPLE_PORTFOLIO),
                    reports_dir=tmpdir,
                )

            self.assertEqual(final_state.get("workflow_stage"), "completed")
            self.assertEqual(final_state["market_research"]["status"], "unavailable")
            self.assertIn("Simulated network timeout", final_state["market_research"]["error_message"])
            self.assertTrue(Path(final_state["report_path"]).exists())

    def test_missing_google_api_key_halts_cleanly(self) -> None:
        get_llm.cache_clear()
        with patch.dict(os.environ, {"GOOGLE_API_KEY": "", "TAVILY_API_KEY": "dummy"}, clear=False):
            with self.assertRaises(ValueError):
                get_llm()
            self.assertFalse(cli_main._validate_api_keys())

    def test_gemini_model_configurable_via_env(self) -> None:
        with patch.dict(os.environ, {"GEMINI_MODEL": "gemini-2.5-pro"}, clear=False):
            settings = get_settings()
            self.assertEqual(settings.gemini_model, "gemini-2.5-pro")


if __name__ == "__main__":
    unittest.main()
