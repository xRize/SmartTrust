"""FastAPI application factory for SmartTrust backend."""
from __future__ import annotations

from contextlib import asynccontextmanager

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.api.routers import auth as auth_router
from app.api.routers import scan as scan_router
from app.api.routers import history as history_router
from app.api.routers import sites as sites_router
from app.api.routers import whitelist as whitelist_router
from app.api.routers import subscriptions as subscriptions_router
from app.api.routers import ai_report as ai_report_router
from app.api.routers import admin as admin_router
from app.core.config import get_settings
from app.core.security import hash_password
from app.db.base import Base
from app.db.models import User  # noqa: F401 - import all models for metadata
from app.db.models.subscription import Subscription
from app.db.models.user import User
from app.db.session import AsyncSessionLocal, engine


async def _init_db_if_needed() -> None:
    """For SQLite/dev, create tables if not yet migrated.

    For production Postgres, Alembic migrations should be run explicitly.
    """
    settings = get_settings()
    if settings.database_url.startswith("sqlite"):
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)


async def _seed_admin() -> None:
    settings = get_settings()
    if not settings.seed_admin:
        return
    async with AsyncSessionLocal() as db:
        existing = (
            await db.execute(select(User).where(User.email == settings.seed_admin_email))
        ).scalar_one_or_none()
        if existing:
            return
        user = User(
            email=settings.seed_admin_email,
            hashed_password=hash_password(settings.seed_admin_password),
            role="admin",
        )
        db.add(user)
        await db.flush()
        db.add(Subscription(user_id=user.id, tier="premium"))
        await db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await _init_db_if_needed()
    try:
        await _seed_admin()
    except Exception:
        # Seeding is best-effort; never block app startup
        pass
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="SmartTrust (Safey) API",
        version="0.1.0",
        description="Link-safety backend: heuristics, threat intel, and AI verdicts.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_origin_regex=r"^chrome-extension://.*$",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", tags=["meta"])
    async def health() -> dict:
        return {"status": "ok", "app": settings.app_name, "env": settings.env}

    app.include_router(auth_router.router)
    app.include_router(scan_router.router)
    app.include_router(history_router.router)
    app.include_router(sites_router.router)
    app.include_router(whitelist_router.router)
    app.include_router(subscriptions_router.router)
    app.include_router(ai_report_router.router)
    app.include_router(admin_router.router)

    # Configure logging
    logging.basicConfig(
        level=logging.INFO if settings.env == "prod" else logging.DEBUG,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    logger = logging.getLogger(__name__)
    logger.info("Application starting up...")

    return app


app = create_app()
