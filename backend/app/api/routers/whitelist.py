"""Whitelist CRUD."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.models.site import WhitelistEntry
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.site import WhitelistIn, WhitelistOut

router = APIRouter(prefix="/whitelist", tags=["whitelist"])


@router.get("", response_model=list[WhitelistOut])
async def list_whitelist(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[WhitelistOut]:
    rows = (
        await db.execute(select(WhitelistEntry).where(WhitelistEntry.user_id == user.id))
    ).scalars().all()
    return [WhitelistOut.model_validate(r) for r in rows]


@router.post("", response_model=WhitelistOut, status_code=status.HTTP_201_CREATED)
async def create_whitelist(
    payload: WhitelistIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WhitelistOut:
    domain = payload.domain.lower().strip()
    existing = (
        await db.execute(
            select(WhitelistEntry).where(
                WhitelistEntry.user_id == user.id, WhitelistEntry.domain == domain
            )
        )
    ).scalar_one_or_none()
    if existing:
        existing.note = payload.note
        row = existing
    else:
        row = WhitelistEntry(user_id=user.id, domain=domain, note=payload.note)
        db.add(row)
    await db.commit()
    await db.refresh(row)
    return WhitelistOut.model_validate(row)


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_whitelist(
    entry_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    row = await db.get(WhitelistEntry, entry_id)
    if not row or row.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    await db.delete(row)
    await db.commit()
