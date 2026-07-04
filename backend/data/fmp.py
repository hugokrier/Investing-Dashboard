"""Financial Modeling Prep fallback — stub for M7."""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

SOURCE_ID = "fmp"


def fetch_fundamentals(ticker: str, api_key: str | None = None) -> dict[str, Any]:
    if not api_key:
        return {"ticker": ticker, "error": "FMP API key not configured", "_source": SOURCE_ID}
    logger.warning("FMP source not yet implemented for %s", ticker)
    return {"ticker": ticker, "error": "FMP source not yet implemented", "_source": SOURCE_ID}
