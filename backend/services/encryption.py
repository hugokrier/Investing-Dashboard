"""Fernet encryption for broker credentials stored in SQLite."""

from __future__ import annotations

import base64
import hashlib
import json
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

from backend.config import get_settings


def _derive_fernet_key(secret: str) -> bytes:
    digest = hashlib.sha256(secret.encode()).digest()
    return base64.urlsafe_b64encode(digest)


def _get_fernet() -> Fernet:
    settings = get_settings()
    if not settings.secret_key:
        raise ValueError(
            "SECRET_KEY is not set. Copy .env.example to .env and generate a key."
        )
    return Fernet(_derive_fernet_key(settings.secret_key))


def encrypt_credentials(data: dict[str, Any]) -> str:
    payload = json.dumps(data).encode()
    return _get_fernet().encrypt(payload).decode()


def decrypt_credentials(token: str) -> dict[str, Any]:
    try:
        payload = _get_fernet().decrypt(token.encode())
    except InvalidToken as exc:
        raise ValueError("Invalid or corrupted credentials") from exc
    return json.loads(payload.decode())
