"""Shared pytest fixtures: isolated SQLite DB, ASGI test client."""
from __future__ import annotations

import os

# Use a file-based test DB to allow background tasks to share it
os.environ.setdefault("ST_DATABASE_URL", "sqlite+aiosqlite:///./test.db")
os.environ.setdefault("ST_SEED_ADMIN", "false")
os.environ.setdefault("ST_JWT_SECRET", "test-secret-please-change")

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.session import get_db
from app.main import app


@pytest_asyncio.fixture
async def db_engine():
    db_url = os.environ.get("ST_DATABASE_URL")
    engine = create_async_engine(db_url, future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()
    if "./test.db" in db_url:
        try:
            os.remove("./test.db")
        except PermissionError:
            pass # Might be locked on Windows, but this is Linux
        except FileNotFoundError:
            pass


@pytest_asyncio.fixture(autouse=True)
async def clear_cache():
    from app.api.routers import scan
    scan._cache = None
    yield

@pytest_asyncio.fixture
async def client(db_engine):
    TestSession = async_sessionmaker(db_engine, expire_on_commit=False)

    async def _override_get_db():
        async with TestSession() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def db(db_engine):
    TestSession = async_sessionmaker(db_engine, expire_on_commit=False)
    async with TestSession() as session:
        yield session
