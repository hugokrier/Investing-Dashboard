"""Broker adapter registry."""

from __future__ import annotations

from backend.brokers.base import BrokerAdapter
from backend.brokers.degiro import DeGiroAdapter

_REGISTRY: dict[str, type[BrokerAdapter]] = {
    "degiro": DeGiroAdapter,
}


def get_broker_adapter(broker: str) -> BrokerAdapter:
    cls = _REGISTRY.get(broker.lower())
    if cls is None:
        raise ValueError(f"Unsupported broker: {broker}. Available: {list(_REGISTRY)}")
    return cls()


def list_brokers() -> list[str]:
    return list(_REGISTRY.keys())
