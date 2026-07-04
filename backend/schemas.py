"""Pydantic request/response schemas."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    base_currency: str

    model_config = {"from_attributes": True}


class DeGiroCredentialsIn(BaseModel):
    username: str
    password: str
    int_account: int = 0


class AccountCreate(BaseModel):
    broker: str = Field(description="Broker id, e.g. degiro")
    account_name: str
    credentials: DeGiroCredentialsIn


class AccountOut(BaseModel):
    id: int
    broker: str
    account_name: str
    last_synced_at: Optional[datetime]
    sync_status: str
    sync_error: Optional[str]
    broker_account_id: Optional[str]

    model_config = {"from_attributes": True}


class PositionOut(BaseModel):
    id: int
    account_id: int
    broker: str
    ticker: str
    name: Optional[str]
    isin: Optional[str]
    shares: float
    avg_cost: float
    current_price: Optional[float]
    market_value: Optional[float]
    unrealised_pnl: Optional[float]
    currency: str
    acquired_at: Optional[date]
    last_synced_at: Optional[datetime]

    model_config = {"from_attributes": True}


class PortfolioSummary(BaseModel):
    total_market_value: float
    total_unrealised_pnl: float
    position_count: int
    accounts: List[AccountOut]
    positions: List[PositionOut]


class SyncResult(BaseModel):
    account_id: int
    broker: str
    positions_synced: int
    synced_at: str


class ScoreOut(BaseModel):
    ticker: str
    name: Optional[str] = None
    total: Optional[float] = None
    grade: Optional[str] = None
    verdict: Optional[str] = None
    breakdown: Optional[List[Dict[str, Any]]] = None
    flags: Optional[List[str]] = None
    fundamentals: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class ScreenerRequest(BaseModel):
    universes: List[str] = Field(default_factory=lambda: ["sp500"])
    custom_tickers: List[str] = Field(default_factory=list)
    top_n: int = 20
    exclude_owned: bool = True


class HealthOut(BaseModel):
    status: str
    version: str
