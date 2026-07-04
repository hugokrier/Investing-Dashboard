"""FastAPI application factory."""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import accounts, health, portfolio, scores, users
from backend.database import init_db
from backend.services.seed import seed_default_user

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    app = FastAPI(
        title="Value Investor",
        description="Local investment intelligence dashboard",
        version="0.1.0-m1",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://localhost:3000", "http://localhost:8000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router, prefix="/api")
    app.include_router(users.router, prefix="/api")
    app.include_router(accounts.router, prefix="/api")
    app.include_router(portfolio.router, prefix="/api")
    app.include_router(scores.router, prefix="/api")

    @app.on_event("startup")
    def on_startup() -> None:
        logging.basicConfig(level=logging.INFO)
        init_db()
        from backend.database import SessionLocal

        db = SessionLocal()
        try:
            seed_default_user(db)
        finally:
            db.close()
        logger.info("Database initialized, default user seeded")

    @app.get("/")
    def root() -> dict:
        return {
            "app": "Value Investor",
            "docs": "/docs",
            "health": "/api/health",
        }

    return app
