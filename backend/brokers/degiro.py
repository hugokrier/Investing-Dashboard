"""
DeGiro broker adapter
=====================
Connects to DeGiro via the unofficial degiro-connector library.
Business logic preserved from the original degiro_client.py prototype.
"""

from __future__ import annotations

import logging
from typing import Any

from backend.brokers.base import BrokerAdapter

logger = logging.getLogger(__name__)


class DeGiroAdapter(BrokerAdapter):
    broker_id = "degiro"

    def __init__(self) -> None:
        self._api: Any = None
        self._int_account: int = 0

    def connect(self, credentials: dict[str, Any]) -> None:
        try:
            from degiro_connector.trading.api import API as TradingAPI
            from degiro_connector.trading.models.credentials import Credentials
        except ImportError as exc:
            raise ImportError(
                "degiro-connector not installed. Run: pip install degiro-connector"
            ) from exc

        int_account = int(credentials.get("int_account") or 0)
        creds = Credentials(
            username=credentials["username"],
            password=credentials["password"],
            int_account=int_account if int_account else None,
        )

        self._api = TradingAPI(credentials=creds)
        logger.info("Connecting to DeGiro …")
        self._api.connect()

        if not int_account:
            client_info = self._api.get_client_info()
            int_account = client_info.int_account
            logger.info("Detected DeGiro int_account: %s", int_account)
            self._api.credentials.int_account = int_account

        self._int_account = int_account

    def get_positions(self) -> list[dict[str, Any]]:
        if self._api is None:
            raise RuntimeError("DeGiro adapter not connected")

        logger.info("Fetching DeGiro portfolio …")
        portfolio_response = self._api.get_portfolio()

        positions: list[dict[str, Any]] = []
        if not portfolio_response:
            logger.warning("DeGiro returned empty portfolio.")
            return positions

        for item in portfolio_response.portfolio.value:
            row: dict[str, Any] = {v.name: v.value for v in item.value}
            if row.get("positionType") != "PRODUCT":
                continue

            product_id = row.get("id")
            product_info = _get_product_info(self._api, product_id)

            positions.append(
                {
                    "ticker": product_info.get("symbol", ""),
                    "name": product_info.get("name", row.get("id", "")),
                    "isin": product_info.get("isin", ""),
                    "quantity": float(row.get("size", 0)),
                    "avg_price": float(row.get("breakEvenPrice", 0)),
                    "current_price": float(row.get("price", 0)),
                    "market_value": float(row.get("value", 0)),
                    "unrealised_pnl": float(row.get("pl", 0)),
                    "currency": product_info.get("currency", ""),
                    "source": "degiro",
                }
            )

        logger.info("DeGiro: found %d positions.", len(positions))
        return positions

    def disconnect(self) -> None:
        self._api = None

    @property
    def int_account(self) -> int:
        return self._int_account


def _get_product_info(api: Any, product_id: str) -> dict[str, Any]:
    """Fetch product details (symbol, name, ISIN) for a given product ID."""
    try:
        from degiro_connector.trading.models.product_search import ProductsInfoRequest

        request = ProductsInfoRequest(products=[int(product_id)])
        info = api.get_products_info(request=request, raw=False)
        product = info.data.get(str(product_id), {})
        return {
            "symbol": product.get("symbol", ""),
            "name": product.get("name", ""),
            "isin": product.get("isin", ""),
            "currency": product.get("currency", ""),
        }
    except Exception as exc:
        logger.debug("Could not fetch product info for %s: %s", product_id, exc)
        return {}


def get_portfolio(username: str, password: str, int_account: int = 0) -> list[dict[str, Any]]:
    """Backward-compatible helper from the original degiro_client.py."""
    adapter = DeGiroAdapter()
    adapter.connect(
        {
            "username": username,
            "password": password,
            "int_account": int_account,
        }
    )
    try:
        return adapter.get_positions()
    finally:
        adapter.disconnect()
