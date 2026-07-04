"""
Stock Screener
==============
Business logic preserved from the original screener.py prototype.
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.orm import Session

from backend.data.cascade import fetch_batch
from backend.scoring.defaults import VALUE_CRITERIA
from backend.scoring import value_scorer

logger = logging.getLogger(__name__)

SP500_TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "BRK-B", "LLY", "AVGO", "TSLA",
    "JPM", "V", "UNH", "MA", "PG", "HD", "COST", "JNJ", "ABBV", "MRK", "BAC", "KO",
    "CVX", "PEP", "TMO", "ACN", "MCD", "ABT", "CSCO", "LIN", "DHR", "TXN", "NKE", "NEE",
    "PM", "ADBE", "WMT", "ORCL", "CRM", "RTX", "AMD", "QCOM", "LOW", "HON", "AMGN",
    "UPS", "IBM", "CAT", "DE", "GE", "BMY", "SPGI", "BLK", "ISRG", "SYK", "AXP",
    "GILD", "NOW", "VRTX", "REGN", "T", "MDT", "MMM", "PLD", "CB", "CI", "MO", "MDLZ",
    "SO", "DUK", "SHW", "ZTS", "LRCX", "ELV", "WFC", "USB", "GS", "MS", "C", "BK",
    "PNC", "AIG", "AFL", "TRV", "HIG", "MET", "PRU", "LMT", "NOC", "GD", "BA", "TDG",
    "EMR", "ETN", "PH", "ROK", "DOV", "IEX", "FAST", "CTAS", "RSG", "WM", "ECL",
    "APD", "PPG", "SWK", "IR", "XOM", "COP", "EOG", "SLB", "PSX", "VLO", "MPC",
]

NASDAQ100_TICKERS = [
    "AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL", "TSLA", "AVGO", "ASML", "COST",
    "NFLX", "AZN", "AMD", "ADBE", "QCOM", "CSCO", "TMUS", "INTC", "AMAT", "AMGN",
    "ISRG", "TXN", "INTU", "HON", "BKNG", "VRTX", "REGN", "MDLZ", "ADI", "GILD",
    "PANW", "LRCX", "SBUX", "MNST", "MU", "KLAC", "CDNS", "SNPS", "MELI", "KDP",
    "ORLY", "WDAY", "CTAS", "NXPI", "FTNT", "ADP", "PAYX", "ABNB", "TEAM", "DXCM",
    "ALGN", "ODFL", "CPRT", "VRSK", "BIIB", "ILMN", "WBA", "SIRI", "PCAR", "IDXX",
    "EXC", "ROST", "DLTR", "XEL", "FAST", "ANSS", "CTSH", "ZM", "DOCU", "OKTA",
]

EUROSTOXX50_TICKERS = [
    "ASML.AS", "LVMH.PA", "SAP.DE", "SIEMENS.DE", "AIR.PA", "SAN.MC", "BNP.PA",
    "INGA.AS", "ALV.DE", "MUV2.DE", "ABI.BR", "AD.AS", "ADS.DE", "AI.PA", "AIR.PA",
    "ENI.MI", "OR.PA", "SIE.DE", "BAS.DE", "BAYN.DE", "BMW.DE", "DAI.DE", "DBK.DE",
    "DPW.DE", "DTE.DE", "EOAN.DE", "FME.DE", "FRE.DE", "HEN3.DE", "IFX.DE",
    "LIN.DE", "MBG.DE", "MTX.DE", "MUV2.DE", "SAP.DE", "TKA.DE", "VOW3.DE",
]

FTSE100_TICKERS = [
    "AZN.L", "HSBA.L", "ULVR.L", "DGE.L", "RIO.L", "BP.L", "GSK.L", "SHEL.L",
    "BHP.L", "LSEG.L", "REL.L", "NG.L", "BATS.L", "LLOY.L", "NWG.L", "VOD.L",
    "BARC.L", "PRU.L", "STAN.L", "FLTR.L", "WPP.L", "AV.L", "INF.L", "BT.L",
    "MNDI.L", "SKG.L", "SSE.L", "IMB.L", "CNA.L", "CPG.L", "EXPN.L", "IHG.L",
]

UNIVERSE_MAP = {
    "sp500": SP500_TICKERS,
    "nasdaq100": NASDAQ100_TICKERS,
    "eurostoxx50": EUROSTOXX50_TICKERS,
    "ftse100": FTSE100_TICKERS,
}


def run(
    db: Session,
    universes: list[str],
    custom_tickers: list[str],
    existing_tickers: set[str],
    thresholds: dict | None = None,
    top_n: int = 20,
) -> list[dict[str, Any]]:
    thresholds = thresholds or VALUE_CRITERIA

    all_tickers: set[str] = {t.upper() for t in custom_tickers}
    for universe in universes:
        all_tickers.update(UNIVERSE_MAP.get(universe, []))
    candidate_tickers = sorted(all_tickers - {t.upper() for t in existing_tickers})

    logger.info(
        "Screening %d tickers across %s (excluding %d holdings)",
        len(candidate_tickers),
        universes,
        len(existing_tickers),
    )

    fundamentals = fetch_batch(db, candidate_tickers, delay=0.3)

    scored: list[dict[str, Any]] = []
    for ticker, data in fundamentals.items():
        if data.get("error"):
            continue
        if not data.get("price"):
            continue
        result = value_scorer.score(data, thresholds)
        result.update(
            {
                "sector": data.get("sector", ""),
                "industry": data.get("industry", ""),
                "price": data.get("price"),
                "market_cap": data.get("market_cap"),
                "pe_ttm": data.get("pe_ttm"),
                "pb": data.get("pb"),
                "roe": data.get("roe"),
                "net_margin": data.get("net_margin"),
                "dividend_yield": data.get("dividend_yield"),
                "pct_off_high": data.get("pct_off_high"),
            }
        )
        scored.append(result)

    scored.sort(key=lambda x: x["total"], reverse=True)
    logger.info("Screener: %d valid results. Returning top %d.", len(scored), top_n)
    return scored[:top_n]
