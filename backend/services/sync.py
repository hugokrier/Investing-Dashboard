"""Portfolio sync — pull positions from broker adapters into SQLite."""

from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy.orm import Session

from backend.brokers.registry import get_broker_adapter
from backend.models import Account, Position
from backend.services.encryption import decrypt_credentials, encrypt_credentials

logger = logging.getLogger(__name__)


def sync_account(db: Session, account: Account) -> dict:
    if not account.credentials_encrypted:
        raise ValueError(f"Account {account.id} has no credentials configured")

    credentials = decrypt_credentials(account.credentials_encrypted)
    adapter = get_broker_adapter(account.broker)

    try:
        adapter.connect(credentials)
        raw_positions = adapter.get_positions()
        if adapter.int_account and not credentials.get("int_account"):
            credentials["int_account"] = adapter.int_account
            account.credentials_encrypted = encrypt_credentials(credentials)
            account.broker_account_id = str(adapter.int_account)
    except Exception as exc:
        account.sync_status = "error"
        account.sync_error = str(exc)
        db.commit()
        logger.exception("Sync failed for account %s", account.id)
        raise
    finally:
        adapter.disconnect()

    synced_tickers: set[str] = set()
    now = datetime.utcnow()

    for row in raw_positions:
        ticker = (row.get("ticker") or "").upper()
        if not ticker:
            continue

        synced_tickers.add(ticker)
        position = (
            db.query(Position)
            .filter(Position.account_id == account.id, Position.ticker == ticker)
            .first()
        )

        if position is None:
            position = Position(
                account_id=account.id,
                ticker=ticker,
                shares=row.get("quantity", 0),
                avg_cost=row.get("avg_price", 0),
                currency=row.get("currency") or account.user.base_currency,
            )
            db.add(position)

        position.name = row.get("name")
        position.isin = row.get("isin")
        position.shares = float(row.get("quantity", 0))
        position.avg_cost = float(row.get("avg_price", 0))
        position.current_price = row.get("current_price")
        position.market_value = row.get("market_value")
        position.unrealised_pnl = row.get("unrealised_pnl")
        position.currency = row.get("currency") or position.currency
        position.last_synced_at = now

    stale = (
        db.query(Position)
        .filter(Position.account_id == account.id, ~Position.ticker.in_(synced_tickers))
        .all()
    )
    for position in stale:
        db.delete(position)

    if credentials.get("int_account"):
        account.broker_account_id = str(credentials["int_account"])

    account.last_synced_at = now
    account.sync_status = "ok"
    account.sync_error = None
    db.commit()

    return {
        "account_id": account.id,
        "broker": account.broker,
        "positions_synced": len(synced_tickers),
        "synced_at": now.isoformat(),
    }
