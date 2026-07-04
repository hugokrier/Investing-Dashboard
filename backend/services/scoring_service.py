"""Scoring service — fetch fundamentals and persist scores."""

from __future__ import annotations

import json
from datetime import datetime

from sqlalchemy.orm import Session

from backend.data.cascade import fetch_fundamentals
from backend.models import Position, Score
from backend.scoring.defaults import VALUE_CRITERIA
from backend.scoring import value_scorer


def score_ticker(
    db: Session,
    user_id: int,
    ticker: str,
    *,
    thresholds: dict | None = None,
    persist: bool = True,
) -> dict:
    fundamentals = fetch_fundamentals(db, ticker)
    if fundamentals.get("error"):
        return {
            "ticker": ticker,
            "error": fundamentals["error"],
            "fundamentals": fundamentals,
        }

    result = value_scorer.score(fundamentals, thresholds or VALUE_CRITERIA)
    result["fundamentals"] = fundamentals

    if persist:
        db.add(
            Score(
                ticker=ticker.upper(),
                user_id=user_id,
                scored_at=datetime.utcnow(),
                total=result["total"],
                breakdown_json=json.dumps(result["breakdown"]),
                verdict=result["verdict"],
                grade=result["grade"],
            )
        )
        db.commit()

    return result


def score_portfolio(db: Session, user_id: int, *, thresholds: dict | None = None) -> list[dict]:
    from backend.models import Account

    positions = (
        db.query(Position)
        .join(Account, Position.account_id == Account.id)
        .filter(Account.user_id == user_id)
        .all()
    )
    tickers = sorted({p.ticker.upper() for p in positions if p.ticker})
    return [score_ticker(db, user_id, ticker, thresholds=thresholds) for ticker in tickers]
