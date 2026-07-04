"""FastAPI dependencies — auth-ready; v1 always returns user_id=1."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User

V1_USER_ID = 1


def get_current_user_id() -> int:
    return V1_USER_ID


def get_current_user(db: Annotated[Session, Depends(get_db)]) -> User:
    user = db.query(User).filter(User.id == V1_USER_ID).first()
    if user is None:
        raise HTTPException(status_code=500, detail="Default user not seeded")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
DbSession = Annotated[Session, Depends(get_db)]
