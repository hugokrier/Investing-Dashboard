"""SQLite-backed fundamentals cache with TTL."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from backend.models import EpsHistory, FundamentalsCache

FUNDAMENTALS_TTL = timedelta(hours=24)


def get_cached(db: Session, ticker: str, source: str, max_age: timedelta = FUNDAMENTALS_TTL) -> dict[str, Any] | None:
    row = (
        db.query(FundamentalsCache)
        .filter(FundamentalsCache.ticker == ticker.upper(), FundamentalsCache.source == source)
        .first()
    )
    if row is None:
        return None
    if datetime.utcnow() - row.fetched_at.replace(tzinfo=None) > max_age:
        return None
    return json.loads(row.data_json)


def store(db: Session, ticker: str, source: str, data: dict[str, Any]) -> None:
    ticker = ticker.upper()
    now = datetime.utcnow()
    payload = json.dumps(data)

    row = (
        db.query(FundamentalsCache)
        .filter(FundamentalsCache.ticker == ticker, FundamentalsCache.source == source)
        .first()
    )
    if row:
        row.fetched_at = now
        row.data_json = payload
    else:
        db.add(
            FundamentalsCache(
                ticker=ticker,
                source=source,
                fetched_at=now,
                data_json=payload,
            )
        )

    eps_history = data.get("eps_history") or []
    for entry in eps_history:
        year = int(entry["year"])
        eps = float(entry["eps"])
        existing = (
            db.query(EpsHistory)
            .filter(EpsHistory.ticker == ticker, EpsHistory.year == year)
            .first()
        )
        if existing:
            existing.eps = eps
        else:
            db.add(EpsHistory(ticker=ticker, year=year, eps=eps))

    db.commit()


def get_stale(db: Session, ticker: str) -> dict[str, Any] | None:
    """Return last known cached data regardless of TTL."""
    row = (
        db.query(FundamentalsCache)
        .filter(FundamentalsCache.ticker == ticker.upper())
        .order_by(FundamentalsCache.fetched_at.desc())
        .first()
    )
    if row is None:
        return None
    data = json.loads(row.data_json)
    data["_cached_at"] = row.fetched_at.isoformat()
    data["_stale"] = True
    return data
