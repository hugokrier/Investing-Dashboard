"""Seed default user (v1: always user_id=1)."""

from sqlalchemy.orm import Session

from backend.models import User


def seed_default_user(db: Session) -> User:
    user = db.query(User).filter(User.id == 1).first()
    if user:
        return user

    user = User(
        id=1,
        name="Hugo Krier",
        email="hugo@localhost",
        base_currency="EUR",
        settings_json="{}",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
