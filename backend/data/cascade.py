"""
Tiered data source cascade
==========================
Priority: Yahoo → FMP → Alpha Vantage → cached DB (SPEC §5.2).
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.orm import Session

from backend.data import alpha_vantage, cache, fmp, yahoo

logger = logging.getLogger(__name__)


def fetch_fundamentals(
    db: Session,
    ticker: str,
    *,
    fmp_api_key: str | None = None,
    alpha_vantage_api_key: str | None = None,
    force_refresh: bool = False,
) -> dict[str, Any]:
    ticker = ticker.upper()

    if not force_refresh:
        cached = cache.get_cached(db, ticker, yahoo.SOURCE_ID)
        if cached and not cached.get("error"):
            cached["_from_cache"] = True
            return cached

    sources: list[tuple[str, dict[str, Any]]] = [
        ("yahoo", {"ticker": ticker}),
        ("fmp", {"ticker": ticker, "api_key": fmp_api_key}),
        ("alpha_vantage", {"ticker": ticker, "api_key": alpha_vantage_api_key}),
    ]

    for source_name, kwargs in sources:
        data = _fetch_from_source(source_name, **kwargs)
        if data and not data.get("error"):
            source_id = data.get("_source", source_name)
            cache.store(db, ticker, source_id, data)
            data["_from_cache"] = False
            return data
        logger.info("Source %s failed for %s: %s", source_name, ticker, data.get("error"))

    stale = cache.get_stale(db, ticker)
    if stale:
        logger.warning("All live sources failed for %s — returning stale cache", ticker)
        return stale

    return {"ticker": ticker, "error": "All data sources failed", "name": ticker}


def _fetch_from_source(source_name: str, **kwargs: Any) -> dict[str, Any]:
    if source_name == "yahoo":
        return yahoo.fetch_fundamentals(kwargs["ticker"])
    if source_name == "fmp":
        return fmp.fetch_fundamentals(kwargs["ticker"], api_key=kwargs.get("api_key"))
    if source_name == "alpha_vantage":
        return alpha_vantage.fetch_fundamentals(kwargs["ticker"], api_key=kwargs.get("api_key"))
    raise ValueError(f"Unknown source: {source_name}")


def fetch_batch(
    db: Session,
    tickers: list[str],
    delay: float = 0.5,
    **kwargs: Any,
) -> dict[str, dict[str, Any]]:
    import time

    results: dict[str, dict[str, Any]] = {}
    for i, ticker in enumerate(tickers, 1):
        logger.info("Cascade fetch %s (%d/%d)", ticker, i, len(tickers))
        results[ticker] = fetch_fundamentals(db, ticker, **kwargs)
        if delay:
            time.sleep(delay)
    return results
