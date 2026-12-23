"""Deterministic Python tools for reading and analyzing the portfolio JSON.

All mathematical calculations (totals, weights, sector allocations, and basic
concentration risk checks) are performed strictly in Python without calling Gemini.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

REQUIRED_ASSET_FIELDS = (
    "symbol",
    "sector",
    "quantity",
    "purchase_price",
    "total_invested",
    "purchase_date",
)


def _to_float(value: Any, field_name: str, symbol: str) -> float:
    """Convert a numeric field to float with a clear validation error."""
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"Asset '{symbol}' has an invalid numeric value for '{field_name}': {value!r}"
        ) from exc
    if number < 0:
        raise ValueError(
            f"Asset '{symbol}' cannot have a negative '{field_name}': {number}"
        )
    return number


def load_portfolio_json(portfolio_path: str | Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Load and validate portfolio holdings from a JSON file.

    Supports both:
    - An object containing an ``assets`` list and optional metadata fields.
    - A top-level JSON list of asset objects.
    """
    path = Path(portfolio_path)
    if not path.exists():
        raise FileNotFoundError(f"Portfolio file not found: {path}")
    if not path.is_file():
        raise ValueError(f"Portfolio path is not a file: {path}")

    try:
        raw_data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in portfolio file '{path}': {exc}") from exc

    if isinstance(raw_data, dict):
        raw_assets = raw_data.get("assets")
        metadata = {
            "portfolio_name": raw_data.get("portfolio_name", "Investment Portfolio"),
            "is_sample_data": bool(raw_data.get("is_sample_data", False)),
            "currency": raw_data.get("currency", "USD"),
            "data_disclaimer": raw_data.get("data_disclaimer", ""),
            "source_file": str(path),
        }
    elif isinstance(raw_data, list):
        raw_assets = raw_data
        metadata = {
            "portfolio_name": "Investment Portfolio",
            "is_sample_data": False,
            "currency": "USD",
            "data_disclaimer": "",
            "source_file": str(path),
        }
    else:
        raise ValueError("Portfolio JSON must be a JSON object with 'assets' or a JSON array.")

    if not isinstance(raw_assets, list) or not raw_assets:
        raise ValueError("Portfolio JSON must contain at least one asset entry.")

    normalized_assets: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_assets):
        if not isinstance(item, dict):
            raise ValueError(f"Asset entry at index {idx} must be a JSON object.")

        missing = [field for field in REQUIRED_ASSET_FIELDS if field not in item]
        if missing:
            raise ValueError(
                f"Asset entry at index {idx} is missing required fields: {', '.join(missing)}"
            )

        symbol = str(item["symbol"]).strip().upper()
        sector = str(item["sector"]).strip()
        purchase_date = str(item["purchase_date"]).strip()
        if not symbol or not sector or not purchase_date:
            raise ValueError(f"Asset entry at index {idx} has empty symbol, sector, or purchase_date.")

        quantity = _to_float(item["quantity"], "quantity", symbol)
        purchase_price = _to_float(item["purchase_price"], "purchase_price", symbol)
        total_invested = _to_float(item["total_invested"], "total_invested", symbol)
        computed_cost = round(quantity * purchase_price, 2)

        normalized_assets.append(
            {
                "symbol": symbol,
                "sector": sector,
                "quantity": quantity,
                "purchase_price": round(purchase_price, 2),
                "total_invested": round(total_invested, 2),
                "computed_cost": computed_cost,
                "cost_matches_quantity_x_price": abs(total_invested - computed_cost) <= 0.05,
                "purchase_date": purchase_date,
            }
        )

    return metadata, normalized_assets


def analyze_portfolio_metrics(assets: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute portfolio totals, allocations, and diversification/concentration risks."""
    if not assets:
        raise ValueError("Cannot analyze an empty portfolio.")

    total_portfolio_invested = round(sum(asset["total_invested"] for asset in assets), 2)
    if total_portfolio_invested <= 0:
        raise ValueError("Total invested amount must be greater than zero.")

    enriched_assets: list[dict[str, Any]] = []
    sector_totals: dict[str, float] = defaultdict(float)
    sector_symbols: dict[str, list[str]] = defaultdict(list)

    for asset in assets:
        weight_pct = round((asset["total_invested"] / total_portfolio_invested) * 100, 2)
        enriched = {**asset, "allocation_pct": weight_pct}
        enriched_assets.append(enriched)

        sector_totals[asset["sector"]] += asset["total_invested"]
        sector_symbols[asset["sector"]].append(asset["symbol"])

    # Sort assets and sectors descending by capital allocated.
    enriched_assets.sort(key=lambda item: item["total_invested"], reverse=True)

    sector_allocation: list[dict[str, Any]] = []
    for sector, amount in sorted(sector_totals.items(), key=lambda pair: pair[1], reverse=True):
        pct = round((amount / total_portfolio_invested) * 100, 2)
        sector_allocation.append(
            {
                "sector": sector,
                "total_invested": round(amount, 2),
                "allocation_pct": pct,
                "asset_count": len(sector_symbols[sector]),
                "symbols": sector_symbols[sector],
            }
        )

    top_holding = enriched_assets[0]
    top_sector = sector_allocation[0]
    dates = sorted(asset["purchase_date"] for asset in enriched_assets)

    # Identify basic diversification and concentration risks deterministically.
    risk_flags: list[str] = []
    if len(enriched_assets) < 5:
        risk_flags.append(
            f"Low asset count ({len(enriched_assets)} holdings): fewer than 5 positions limits diversification."
        )
    if len(sector_allocation) < 3:
        risk_flags.append(
            f"Low sector breadth ({len(sector_allocation)} sectors): portfolio relies on too few economic sectors."
        )
    if top_holding["allocation_pct"] >= 25.0:
        risk_flags.append(
            f"Single-asset concentration: {top_holding['symbol']} represents "
            f"{top_holding['allocation_pct']:.2f}% of total invested capital (>= 25% threshold)."
        )
    if top_sector["allocation_pct"] >= 40.0:
        risk_flags.append(
            f"Sector concentration risk: {top_sector['sector']} accounts for "
            f"{top_sector['allocation_pct']:.2f}% of total invested capital (>= 40% threshold)."
        )
    if len(enriched_assets) >= 2:
        top_two_pct = round(
            enriched_assets[0]["allocation_pct"] + enriched_assets[1]["allocation_pct"], 2
        )
        if top_two_pct >= 50.0:
            risk_flags.append(
                f"Top-heavy allocation: top 2 holdings ({enriched_assets[0]['symbol']}, "
                f"{enriched_assets[1]['symbol']}) account for {top_two_pct:.2f}% of capital."
            )

    if not risk_flags:
        diversification_summary = (
            f"Balanced spread across {len(enriched_assets)} assets and {len(sector_allocation)} sectors "
            "with no single-asset (>=25%) or single-sector (>=40%) concentration flags."
        )
    else:
        diversification_summary = (
            f"Portfolio spans {len(enriched_assets)} assets across {len(sector_allocation)} sectors, "
            f"with {len(risk_flags)} concentration/diversification notice(s) identified."
        )

    return {
        "total_invested": total_portfolio_invested,
        "asset_count": len(enriched_assets),
        "sector_count": len(sector_allocation),
        "assets": enriched_assets,
        "sector_allocation": sector_allocation,
        "top_holding": {
            "symbol": top_holding["symbol"],
            "sector": top_holding["sector"],
            "allocation_pct": top_holding["allocation_pct"],
            "total_invested": top_holding["total_invested"],
        },
        "top_sector": top_sector,
        "purchase_date_range": {
            "earliest": dates[0],
            "latest": dates[-1],
        },
        "risk_flags": risk_flags,
        "diversification_summary": diversification_summary,
    }
