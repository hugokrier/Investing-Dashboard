"""
Yahoo Finance data source
=========================
Business logic preserved from the original financial_data.py prototype.
"""

from __future__ import annotations

import logging
import math
import time
from typing import Any

logger = logging.getLogger(__name__)

SOURCE_ID = "yahoo"


def fetch_fundamentals(ticker: str) -> dict[str, Any]:
    """Return a dict of fundamental metrics for *ticker*."""
    try:
        import yfinance as yf
    except ImportError as exc:
        raise ImportError("yfinance not installed. Run: pip install yfinance") from exc

    try:
        stock = yf.Ticker(ticker)
        info = stock.info or {}

        revenue = _f(info.get("totalRevenue"))
        net_income = _f(info.get("netIncomeToCommon"))
        ebitda = _f(info.get("ebitda"))
        gross_margins = _pct(info.get("grossMargins"))
        operating_margins = _pct(info.get("operatingMargins"))
        net_margins = _pct(info.get("profitMargins"))

        eps_ttm = _f(info.get("trailingEps"))
        eps_fwd = _f(info.get("forwardEps"))
        book_value_ps = _f(info.get("bookValue"))
        fcf_ps = _f(info.get("freeCashflow"))

        price = _f(info.get("currentPrice") or info.get("regularMarketPrice"))
        market_cap = _f(info.get("marketCap"))
        pe_ttm = _f(info.get("trailingPE"))
        pe_fwd = _f(info.get("forwardPE"))
        pb = _f(info.get("priceToBook"))
        ps = _f(info.get("priceToSalesTrailing12Months"))
        peg = _f(info.get("pegRatio"))
        ev_ebitda = _f(info.get("enterpriseToEbitda"))

        total_debt = _f(info.get("totalDebt"))
        total_cash = _f(info.get("totalCash"))
        current_ratio = _f(info.get("currentRatio"))
        debt_to_equity = _f(info.get("debtToEquity"))
        if debt_to_equity is not None:
            debt_to_equity = debt_to_equity / 100.0

        roe = _pct(info.get("returnOnEquity"))
        roa = _pct(info.get("returnOnAssets"))

        earnings_growth = _pct(info.get("earningsGrowth"))
        revenue_growth = _pct(info.get("revenueGrowth"))

        dividend_rate = _f(info.get("dividendRate"))
        if dividend_rate is not None and price:
            dividend_yield = (dividend_rate / price) * 100.0
        else:
            # Recent yfinance versions return dividendYield already as a percent
            # (e.g. 0.35 meaning 0.35%), unlike most other ratio fields here.
            dividend_yield = _f(info.get("dividendYield"))
        payout_ratio = _pct(info.get("payoutRatio"))

        fcf_yield = None
        if fcf_ps is not None and market_cap and market_cap > 0:
            fcf_yield = (fcf_ps / market_cap) * 100.0

        fifty_two_low = _f(info.get("fiftyTwoWeekLow"))
        fifty_two_high = _f(info.get("fiftyTwoWeekHigh"))
        pct_off_high = None
        if price and fifty_two_high:
            pct_off_high = ((fifty_two_high - price) / fifty_two_high) * 100.0

        sector = info.get("sector", "")
        industry = info.get("industry", "")
        country = info.get("country", "")
        description = info.get("longBusinessSummary", "")[:500]

        eps_cagr_5y = _estimate_eps_cagr(stock)
        eps_history = _extract_eps_history(stock)

        return {
            "ticker": ticker,
            "name": info.get("longName") or info.get("shortName", ticker),
            "sector": sector,
            "industry": industry,
            "country": country,
            "description": description,
            "price": price,
            "market_cap": market_cap,
            "currency": info.get("currency", "USD"),
            "pe_ttm": pe_ttm,
            "pe_fwd": pe_fwd,
            "pb": pb,
            "ps": ps,
            "peg": peg,
            "ev_ebitda": ev_ebitda,
            "gross_margin": gross_margins,
            "operating_margin": operating_margins,
            "net_margin": net_margins,
            "roe": roe,
            "roa": roa,
            "ebitda": ebitda,
            "eps_ttm": eps_ttm,
            "eps_fwd": eps_fwd,
            "book_value_ps": book_value_ps,
            "total_debt": total_debt,
            "total_cash": total_cash,
            "current_ratio": current_ratio,
            "debt_to_equity": debt_to_equity,
            "fcf": fcf_ps,
            "fcf_yield": fcf_yield,
            "earnings_growth": earnings_growth,
            "revenue_growth": revenue_growth,
            "eps_cagr_5y": eps_cagr_5y,
            "eps_history": eps_history,
            "dividend_yield": dividend_yield,
            "payout_ratio": payout_ratio,
            "fifty_two_low": fifty_two_low,
            "fifty_two_high": fifty_two_high,
            "pct_off_high": pct_off_high,
            "_source": SOURCE_ID,
        }

    except Exception as exc:
        logger.warning("Could not fetch fundamentals for %s: %s", ticker, exc)
        return {"ticker": ticker, "name": ticker, "error": str(exc), "_source": SOURCE_ID}


def fetch_batch(tickers: list[str], delay: float = 0.5) -> dict[str, dict[str, Any]]:
    results: dict[str, dict[str, Any]] = {}
    total = len(tickers)
    for i, ticker in enumerate(tickers, 1):
        logger.info("Fetching %s (%d/%d) …", ticker, i, total)
        results[ticker] = fetch_fundamentals(ticker)
        time.sleep(delay)
    return results


def _f(val: Any) -> float | None:
    if val is None:
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None


def _pct(val: Any) -> float | None:
    v = _f(val)
    if v is None:
        return None
    return v * 100.0 if abs(v) <= 10 else v


def _annual_eps_series(stock: Any) -> list[tuple[int, float]]:
    """Annual EPS (most recent first) from the income statement.

    ``Ticker.earnings`` was removed from the Yahoo API and is deprecated in
    yfinance; ``Ticker.income_stmt`` is the supported replacement.
    """
    try:
        income_stmt = stock.income_stmt
        if income_stmt is None or income_stmt.empty:
            return []
        eps_row = None
        for label in ("Diluted EPS", "Basic EPS"):
            if label in income_stmt.index:
                eps_row = income_stmt.loc[label]
                break
        if eps_row is None:
            return []
        series = []
        for period, value in eps_row.items():
            eps = _f(value)
            if eps is not None and not math.isnan(eps):
                series.append((period.year, eps))
        series.sort(key=lambda pair: pair[0], reverse=True)
        return series
    except Exception:
        return []


def _estimate_eps_cagr(stock: Any) -> float | None:
    series = _annual_eps_series(stock)
    if len(series) < 2:
        return None
    vals = [eps for _, eps in reversed(series)]
    if vals[0] <= 0 or vals[-1] <= 0:
        return None
    n = len(vals) - 1
    cagr = ((vals[-1] / vals[0]) ** (1 / n) - 1) * 100.0
    return round(cagr, 2)


def _extract_eps_history(stock: Any) -> list[dict[str, float | int]]:
    series = _annual_eps_series(stock)
    return [{"year": year, "eps": eps} for year, eps in series]
