from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import get_current_user
from app.db.session import get_db
from app.db.models.user import User
from app.db.models.scan import ScanRecord
from app.schemas.scan import VerdictResponse, ReasonDTO

router = APIRouter(prefix="/history", tags=["history"])

@router.get("/", response_model=List[VerdictResponse])
async def get_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    verdict: Optional[str] = Query(None, description="Filter by verdict: SAFE, SUSPICIOUS, DANGEROUS"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    query = (
        select(ScanRecord)
        .where(ScanRecord.user_id == str(current_user.id))
        .options(selectinload(ScanRecord.reasons))
    )
    
    if verdict:
        query = query.where(ScanRecord.verdict == verdict.upper())
        
    query = query.order_by(desc(ScanRecord.created_at)).offset(offset).limit(limit)
    
    result = await db.execute(query)
    records = result.scalars().all()
    
    history = []
    for record in records:
        risk_color, threat_level = VerdictResponse.get_risk_metadata(record.verdict, record.score)
        history.append(VerdictResponse(
            url=record.url,
            url_hash=record.url_hash,
            verdict=record.verdict,
            score=record.score,
            reasons=[
                ReasonDTO(
                    source=r.source,
                    code=r.code,
                    message_i18n_key=r.message_i18n_key,
                    severity=r.severity,
                    detail=r.detail
                ) for r in record.reasons
            ],
            ai_available=(record.tier_used == "ai"),
            cached=True,
            tier_used=record.tier_used,
            timestamp=record.created_at,
            risk_color=risk_color,
            threat_level=threat_level
        ))
    return history
