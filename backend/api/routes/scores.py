from fastapi import APIRouter, Query

from backend.dependencies import CurrentUser, DbSession
from backend.models import Position
from backend.schemas import ScoreOut, ScreenerRequest
from backend.services import screener_service
from backend.services.scoring_service import score_portfolio, score_ticker

router = APIRouter(prefix="/scores", tags=["scores"])


@router.get("/{ticker}", response_model=ScoreOut)
def get_score(
    ticker: str,
    user: CurrentUser,
    db: DbSession,
    refresh: bool = Query(False, description="Bypass fundamentals cache"),
) -> ScoreOut:
    if refresh:
        from backend.data.cascade import fetch_fundamentals

        fetch_fundamentals(db, ticker, force_refresh=True)
    result = score_ticker(db, user.id, ticker.upper())
    return ScoreOut(**result)


@router.post("/portfolio", response_model=list[ScoreOut])
def score_all_holdings(user: CurrentUser, db: DbSession) -> list[ScoreOut]:
    results = score_portfolio(db, user.id)
    return [ScoreOut(**r) for r in results]


@router.post("/screener", response_model=list[ScoreOut])
def run_screener(payload: ScreenerRequest, user: CurrentUser, db: DbSession) -> list[ScoreOut]:
    existing: set[str] = set()
    if payload.exclude_owned:
        from backend.models import Account

        positions = (
            db.query(Position)
            .join(Account, Position.account_id == Account.id)
            .filter(Account.user_id == user.id)
            .all()
        )
        existing = {p.ticker.upper() for p in positions}

    results = screener_service.run(
        db,
        universes=payload.universes,
        custom_tickers=payload.custom_tickers,
        existing_tickers=existing,
        top_n=payload.top_n,
    )
    return [ScoreOut(**r) for r in results]
