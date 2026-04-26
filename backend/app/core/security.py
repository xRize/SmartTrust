"""Password hashing, JWT tokens, and FastAPI auth dependencies."""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import Depends, HTTPException, Request, status
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models.user import ApiKey, User
from app.db.session import get_db

_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
_settings = get_settings()

TokenType = Literal["access", "refresh"]


def hash_password(password: str) -> str:
    return _pwd.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    try:
        return _pwd.verify(password, hashed)
    except Exception:
        return False


def _encode(sub: str, token_type: TokenType, ttl: timedelta, extra: dict | None = None) -> str:
    now = datetime.now(tz=timezone.utc)
    payload = {
        "sub": sub,
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int((now + ttl).timestamp()),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, _settings.jwt_secret, algorithm=_settings.jwt_algorithm)


def create_access_token(user_id: str, role: str) -> str:
    return _encode(
        user_id, "access",
        timedelta(minutes=_settings.access_token_ttl_minutes),
        {"role": role},
    )


def create_refresh_token(user_id: str) -> str:
    return _encode(user_id, "refresh", timedelta(days=_settings.refresh_token_ttl_days))


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, _settings.jwt_secret, algorithms=[_settings.jwt_algorithm])
    except JWTError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc


def generate_api_key() -> tuple[str, str]:
    """Return (plaintext_key, sha256_hash)."""
    raw = "st_" + secrets.token_urlsafe(32)
    h = hashlib.sha256(raw.encode()).hexdigest()
    return raw, h


def hash_api_key(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def _extract_bearer(request: Request) -> str | None:
    auth = request.headers.get("authorization") or request.headers.get("Authorization")
    if not auth:
        return None
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return None


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User:
    """Authenticate via Bearer JWT or X-API-Key."""
    # JWT first
    token = _extract_bearer(request)
    if token:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Wrong token type")
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
        user = await db.get(User, user_id)
        if not user or not user.is_active:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="User not found")
        return user

    # API key
    api_key = request.headers.get("x-api-key") or request.headers.get("X-API-Key")
    if api_key:
        h = hash_api_key(api_key)
        row = (await db.execute(select(ApiKey).where(ApiKey.key_hash == h, ApiKey.revoked == False))).scalar_one_or_none()  # noqa: E712
        if not row:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")
        user = await db.get(User, row.user_id)
        if not user or not user.is_active:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="User inactive")
        return user

    raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")


async def get_current_user_optional(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """Authenticate via Bearer JWT or X-API-Key, but return None if not found."""
    try:
        return await get_current_user(request, db)
    except HTTPException as e:
        if e.status_code == status.HTTP_401_UNAUTHORIZED:
            return None
        raise e


def require_role(*roles: str):
    async def _dep(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Insufficient role")
        return user

    return _dep
