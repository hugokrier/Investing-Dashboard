from fastapi import APIRouter

from backend.dependencies import CurrentUser, DbSession
from backend.models import Account, Position
from backend.schemas import PortfolioSummary, PositionOut

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


@router.get("", response_model=PortfolioSummary)
def get_portfolio(user: CurrentUser, db: DbSession) -> PortfolioSummary:
    accounts = db.query(Account).filter(Account.user_id == user.id).all()
    account_ids = [a.id for a in accounts]
    broker_by_account = {a.id: a.broker for a in accounts}

    positions: list[Position] = []
    if account_ids:
        positions = (
            db.query(Position)
            .filter(Position.account_id.in_(account_ids))
            .order_by(Position.ticker)
            .all()
        )

    position_out = [
        PositionOut(
            id=p.id,
            account_id=p.account_id,
            broker=broker_by_account.get(p.account_id, ""),
            ticker=p.ticker,
            name=p.name,
            isin=p.isin,
            shares=p.shares,
            avg_cost=p.avg_cost,
            current_price=p.current_price,
            market_value=p.market_value,
            unrealised_pnl=p.unrealised_pnl,
            currency=p.currency,
            acquired_at=p.acquired_at,
            last_synced_at=p.last_synced_at,
        )
        for p in positions
    ]

    total_mv = sum(p.market_value or 0 for p in positions)
    total_pnl = sum(p.unrealised_pnl or 0 for p in positions)

    return PortfolioSummary(
        total_market_value=round(total_mv, 2),
        total_unrealised_pnl=round(total_pnl, 2),
        position_count=len(positions),
        accounts=accounts,
        positions=position_out,
    )
