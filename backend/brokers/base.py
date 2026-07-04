"""Broker adapter interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BrokerAdapter(ABC):
    broker_id: str

    @abstractmethod
    def connect(self, credentials: dict[str, Any]) -> None:
        """Authenticate with the broker."""

    @abstractmethod
    def get_positions(self) -> list[dict[str, Any]]:
        """
        Return normalised positions:
        ticker, name, isin, quantity, avg_price, current_price,
        market_value, unrealised_pnl, currency, source
        """

    def get_history(self, ticker: str) -> list[dict[str, Any]]:
        return []

    def disconnect(self) -> None:
        pass
