"""Per-site preferences CRUD."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.models.site import SitePreference
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.site import SiteIn, SiteOut

router = APIRouter(prefix="/sites", tags=["sites"])


@router.get("", response_model=list[SiteOut])
async def list_sites(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[SiteOut]:
    rows = (
        await db.execute(select(SitePreference).where(SitePreference.user_id == user.id))
    ).scalars().all()
    return [SiteOut.model_validate(r) for r in rows]


@router.put("", response_model=SiteOut)
async def upsert_site(
    payload: SiteIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SiteOut:
    domain = payload.domain.lower().strip()
    existing = (
        await db.execute(
            select(SitePreference).where(
                SitePreference.user_id == user.id, SitePreference.domain == domain
            )
        )
    ).scalar_one_or_none()
    if existing:
        existing.enabled = payload.enabled
        row = existing
    else:
        row = SitePreference(user_id=user.id, domain=domain, enabled=payload.enabled)
        db.add(row)
    await db.commit()
    await db.refresh(row)
    return SiteOut.model_validate(row)


@router.delete("/{site_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_site(
    site_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    row = await db.get(SitePreference, site_id)
    if not row or row.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    await db.delete(row)
    await db.commit()
