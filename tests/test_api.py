"""FastAPI endpoint tests verifying portfolio upload, reports, and mocked analysis flow."""

from __future__ import annotations

import json
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.api import app


class TestFastAPIEndpoints(unittest.TestCase):
    """Verify minimal FastAPI endpoints connect cleanly to the backend logic."""

    def setUp(self) -> None:
        self.client = TestClient(app)
        # Ensure active portfolio starts at default sample
        self.client.post("/api/portfolio/reset")

    def tearDown(self) -> None:
        self.client.post("/api/portfolio/reset")
        uploaded = Path("data/uploaded_portfolio.json")
        if uploaded.exists():
            uploaded.unlink()

    def test_health_and_portfolio_endpoints(self) -> None:
        health = self.client.get("/api/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["status"], "ok")

        portfolio = self.client.get("/api/portfolio")
        self.assertEqual(portfolio.status_code, 200)
        payload = portfolio.json()
        self.assertEqual(payload["analysis"]["asset_count"], 6)
        self.assertEqual(payload["analysis"]["total_invested"], 11783.0)

    def test_upload_validation_and_reset(self) -> None:
        bad_res = self.client.post(
            "/api/portfolio/upload",
            files={"file": ("bad.json", b"{invalid", "application/json")},
        )
        self.assertEqual(bad_res.status_code, 400)

        custom_json = json.dumps(
            {
                "portfolio_name": "Uploaded Test Portfolio",
                "assets": [
                    {
                        "symbol": "NVDA",
                        "sector": "Technology",
                        "quantity": 5,
                        "purchase_price": 120.0,
                        "total_invested": 600.0,
                        "purchase_date": "2024-09-01",
                    }
                ],
            }
        ).encode("utf-8")
        ok_res = self.client.post(
            "/api/portfolio/upload",
            files={"file": ("custom.json", custom_json, "application/json")},
        )
        self.assertEqual(ok_res.status_code, 200)
        self.assertEqual(ok_res.json()["analysis"]["total_invested"], 600.0)
        self.assertTrue(ok_res.json()["is_custom_upload"])

        reset_res = self.client.post("/api/portfolio/reset")
        self.assertEqual(reset_res.status_code, 200)
        self.assertFalse(reset_res.json()["is_custom_upload"])
        self.assertEqual(reset_res.json()["analysis"]["asset_count"], 6)

    def test_reports_listing_and_download(self) -> None:
        list_res = self.client.get("/api/reports")
        self.assertEqual(list_res.status_code, 200)
        reports = list_res.json()["reports"]
        if reports:
            first = reports[0]["filename"]
            detail = self.client.get(f"/api/reports/{first}")
            self.assertEqual(detail.status_code, 200)
            self.assertIn("sections", detail.json())

            dl = self.client.get(f"/api/reports/{first}/download")
            self.assertEqual(dl.status_code, 200)
            self.assertIn("text/markdown", dl.headers["content-type"])

        # Path traversal protection check
        bad = self.client.get("/api/reports/..%2Fmain.py")
        self.assertEqual(bad.status_code, 404)

    def test_start_and_poll_mocked_analysis(self) -> None:
        mock_search = {
            "status": "ok",
            "query": "AAPL MSFT market outlook",
            "tavily_answer": "Steady equity demand.",
            "results": [
                {
                    "title": "Market Update",
                    "url": "https://example.com/news",
                    "snippet": "Tech remains active.",
                }
            ],
            "source_urls": ["https://example.com/news"],
            "result_count": 1,
        }

        class FakeLLM:
            def invoke(self, _messages):
                return SimpleNamespace(
                    content=(
                        "## 1. Introduction on Market Landscape\nOverview.\n\n"
                        "## 2. Portfolio Overview\n$11,783.00 invested.\n\n"
                        "## 3. Investment Strategy\nMulti-sector.\n\n"
                        "## 4. Performance Analysis\nCost-basis review.\n\n"
                        "## 5. Recommendations\nRebalance.\n\n"
                        "## 6. Conclusion\nSummary.\n\n"
                        "## 7. References\n- https://example.com/news\n"
                    )
                )

        mock_settings = SimpleNamespace(
            google_api_key="test-google-key",
            tavily_api_key="test-tavily-key",
            gemini_model="gemini-2.5-flash",
            default_portfolio_path=Path("data/portfolio.json"),
            default_reports_dir=Path("reports"),
        )

        created_file = None
        try:
            with (
                patch("app.api.get_settings", return_value=mock_settings),
                patch("app.agents.search_agent.run_market_search", return_value=mock_search),
                patch("app.agents.document_writer_agent.get_llm", return_value=FakeLLM()),
            ):
                start_res = self.client.post("/api/analysis/start")
                self.assertEqual(start_res.status_code, 200)
                job_id = start_res.json()["job_id"]

                status_payload = None
                for _ in range(30):
                    poll = self.client.get(f"/api/analysis/status/{job_id}")
                    self.assertEqual(poll.status_code, 200)
                    status_payload = poll.json()
                    if status_payload["status"] in ("completed", "failed"):
                        break
                    time.sleep(0.1)

                self.assertIsNotNone(status_payload)
                self.assertEqual(status_payload["status"], "completed")
                self.assertEqual(status_payload["progress"], 100)
                self.assertTrue(status_payload["report_filename"])
                created_file = Path("reports") / status_payload["report_filename"]
                self.assertTrue(created_file.exists())
                self.assertIn("market_landscape", status_payload["parsed_sections"])
        finally:
            if created_file and created_file.exists():
                created_file.unlink()


if __name__ == "__main__":
    unittest.main()
