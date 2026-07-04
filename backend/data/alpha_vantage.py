"""Alpha Vantage fallback — stub for M7."""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

SOURCE_ID = "alpha_vantage"


def fetch_fundamentals(ticker: str, api_key: str | None = None) -> dict[str, Any]:
    if not api_key:
        return {"ticker": ticker, "error": "Alpha Vantage API key not configured", "_source": SOURCE_ID}
    logger.warning("Alpha Vantage source not yet implemented for %s", ticker)
    return {"ticker": ticker, "error": "Alpha Vantage source not yet implemented", "_source": SOURCE_ID}
