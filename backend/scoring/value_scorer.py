"""
Value Investing Scorer
======================
Scores a stock 0–100 against a blend of Graham and Buffett criteria.

Business logic preserved from the original value_scorer.py prototype.
"""

from __future__ import annotations

from typing import Any

from backend.scoring.defaults import VALUE_CRITERIA

CRITERIA: list[tuple[str, int, str]] = [
    ("pe_ratio", 12, "P/E ratio ≤ 15 (Graham)"),
    ("pb_ratio", 8, "P/B ratio ≤ 1.5 (Graham)"),
    ("pe_x_pb", 5, "P/E × P/B ≤ 22.5 (Graham combined)"),
    ("current_ratio", 8, "Current ratio ≥ 2.0 (Graham solvency)"),
    ("debt_equity", 8, "Debt/Equity ≤ 0.5 (low leverage)"),
    ("roe", 12, "ROE ≥ 15% (Buffett quality)"),
    ("net_margin", 10, "Net margin ≥ 10% (Buffett quality)"),
    ("fcf_yield", 10, "FCF yield ≥ 4% (owner earnings)"),
    ("earnings_growth", 10, "EPS CAGR ≥ 5% (5-year)"),
    ("revenue_growth", 7, "Revenue CAGR ≥ 3% (5-year)"),
    ("peg", 5, "PEG ≤ 1.5 (growth at reasonable price)"),
    ("dividend", 5, "Dividend yield as bonus"),
]

TOTAL_MAX = sum(pts for _, pts, _ in CRITERIA)


def score(fundamentals: dict[str, Any], thresholds: dict | None = None) -> dict:
    if thresholds is None:
        thresholds = VALUE_CRITERIA

    breakdown = []
    total_earned = 0.0
    flags: list[str] = []
    f = fundamentals

    pe = f.get("pe_ttm") or f.get("pe_fwd")
    max_pe = thresholds.get("max_pe", 15)
    if pe is not None and pe > 0:
        if pe <= max_pe:
            pts = 12
        elif pe <= max_pe * 1.5:
            pts = 12 * (1 - (pe - max_pe) / (max_pe * 0.5))
        else:
            pts = 0
        if pe > 30:
            flags.append(f"High P/E ({pe:.1f}x) — may be overvalued")
    else:
        pts = 0
        if pe is None:
            flags.append("No P/E data — may be unprofitable")
    breakdown.append(_row("pe_ratio", 12, pts, f"P/E = {_fmt(pe, 'x')}"))
    total_earned += pts

    pb = f.get("pb")
    max_pb = thresholds.get("max_pb", 1.5)
    if pb is not None and pb > 0:
        if pb <= max_pb:
            pts = 8
        elif pb <= max_pb * 2:
            pts = 8 * (1 - (pb - max_pb) / max_pb)
        else:
            pts = 0
        if pb > 5:
            flags.append(f"High P/B ({pb:.1f}x) — limited asset-backing")
    else:
        pts = 0
    breakdown.append(_row("pb_ratio", 8, pts, f"P/B = {_fmt(pb, 'x')}"))
    total_earned += pts

    if pe and pb and pe > 0 and pb > 0:
        combined = pe * pb
        max_comb = thresholds.get("max_pe_x_pb", 22.5)
        pts = 5 if combined <= max_comb else max(0, 5 * (1 - (combined - max_comb) / max_comb))
    else:
        pts = 0
        combined = None
    breakdown.append(_row("pe_x_pb", 5, pts, f"P/E × P/B = {_fmt(combined)}"))
    total_earned += pts

    cr = f.get("current_ratio")
    min_cr = thresholds.get("min_current_ratio", 2.0)
    if cr is not None:
        if cr >= min_cr:
            pts = 8
        elif cr >= 1.0:
            pts = 8 * ((cr - 1.0) / (min_cr - 1.0))
        else:
            pts = 0
            flags.append(f"Current ratio {cr:.2f} < 1 — liquidity risk!")
    else:
        pts = 0
    breakdown.append(_row("current_ratio", 8, pts, f"Current ratio = {_fmt(cr)}"))
    total_earned += pts

    de = f.get("debt_to_equity")
    max_de = thresholds.get("max_debt_equity", 0.5)
    if de is not None:
        if de <= max_de:
            pts = 8
        elif de <= max_de * 3:
            pts = max(0, 8 * (1 - (de - max_de) / (max_de * 2)))
        else:
            pts = 0
        if de > 2.0:
            flags.append(f"High D/E ({de:.2f}x) — heavy leverage")
    else:
        pts = 0
    breakdown.append(_row("debt_equity", 8, pts, f"D/E = {_fmt(de, 'x')}"))
    total_earned += pts

    roe = f.get("roe")
    min_roe = thresholds.get("min_roe", 15.0)
    if roe is not None:
        if roe >= min_roe:
            pts = 12
        elif roe >= 0:
            pts = 12 * (roe / min_roe)
        else:
            pts = 0
            flags.append(f"Negative ROE ({roe:.1f}%) — company destroying equity")
    else:
        pts = 0
    breakdown.append(_row("roe", 12, pts, f"ROE = {_fmt(roe, '%')}"))
    total_earned += pts

    margin = f.get("net_margin")
    min_margin = thresholds.get("min_net_margin", 10.0)
    if margin is not None:
        if margin >= min_margin:
            pts = 10
        elif margin >= 0:
            pts = 10 * (margin / min_margin)
        else:
            pts = 0
            flags.append(f"Negative margins ({margin:.1f}%) — unprofitable")
    else:
        pts = 0
    breakdown.append(_row("net_margin", 10, pts, f"Net margin = {_fmt(margin, '%')}"))
    total_earned += pts

    fcf_yield = f.get("fcf_yield")
    min_fcf = thresholds.get("min_fcf_yield", 4.0)
    if fcf_yield is not None:
        if fcf_yield >= min_fcf:
            pts = 10
        elif fcf_yield >= 0:
            pts = 10 * (fcf_yield / min_fcf)
        else:
            pts = 0
            flags.append("Negative FCF — cash burn")
    else:
        pts = 0
    breakdown.append(_row("fcf_yield", 10, pts, f"FCF yield = {_fmt(fcf_yield, '%')}"))
    total_earned += pts

    eg = f.get("eps_cagr_5y") or f.get("earnings_growth")
    min_eg = thresholds.get("min_earnings_growth_5y", 5.0)
    if eg is not None:
        if eg >= min_eg:
            pts = 10
        elif eg >= 0:
            pts = 10 * (eg / min_eg)
        else:
            pts = 0
    else:
        pts = 0
    breakdown.append(_row("earnings_growth", 10, pts, f"EPS CAGR = {_fmt(eg, '%')}"))
    total_earned += pts

    rg = f.get("revenue_growth")
    min_rg = thresholds.get("min_revenue_growth_5y", 3.0)
    if rg is not None:
        if rg >= min_rg:
            pts = 7
        elif rg >= 0:
            pts = 7 * (rg / min_rg)
        else:
            pts = 0
    else:
        pts = 0
    breakdown.append(_row("revenue_growth", 7, pts, f"Revenue growth = {_fmt(rg, '%')}"))
    total_earned += pts

    peg = f.get("peg")
    max_peg = thresholds.get("max_peg", 1.5)
    if peg is not None and peg > 0:
        if peg <= max_peg:
            pts = 5
        elif peg <= max_peg * 2:
            pts = 5 * (1 - (peg - max_peg) / max_peg)
        else:
            pts = 0
    else:
        pts = 0
    breakdown.append(_row("peg", 5, pts, f"PEG = {_fmt(peg, 'x')}"))
    total_earned += pts

    div = f.get("dividend_yield")
    if div and div > 0:
        pts = min(5, div / 2)
    else:
        pts = 0
    breakdown.append(_row("dividend", 5, pts, f"Dividend yield = {_fmt(div, '%')}"))
    total_earned += pts

    score_pct = min(100.0, (total_earned / TOTAL_MAX) * 100.0)
    grade = _grade(score_pct)
    verdict = _verdict(score_pct, flags)

    return {
        "ticker": f.get("ticker", ""),
        "name": f.get("name", ""),
        "total": round(score_pct, 1),
        "grade": grade,
        "breakdown": breakdown,
        "flags": flags,
        "verdict": verdict,
    }


def _row(key: str, max_pts: int, earned: float, detail: str) -> dict:
    label = next((lbl for c, _, lbl in CRITERIA if c == key), key)
    return {
        "criterion": label,
        "max": max_pts,
        "earned": round(earned, 1),
        "pct": round(earned / max_pts * 100 if max_pts else 0, 0),
        "detail": detail,
    }


def _fmt(val: Any, suffix: str = "") -> str:
    if val is None:
        return "N/A"
    return f"{val:.2f}{suffix}"


def _grade(score: float) -> str:
    if score >= 85:
        return "A+"
    if score >= 75:
        return "A"
    if score >= 65:
        return "B"
    if score >= 50:
        return "C"
    if score >= 35:
        return "D"
    return "F"


def _verdict(score: float, flags: list[str]) -> str:
    critical_flags = [f for f in flags if "!" in f or "Negative" in f]
    if critical_flags:
        return "⚠️  Watch — critical flags present"
    if score >= 75:
        return "✅  Strong value candidate"
    if score >= 55:
        return "🔍  Moderate value — investigate further"
    if score >= 35:
        return "⚖️  Fair value or stretched"
    return "❌  Fails value criteria"
