from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.db.session import get_db
from app.db.models.scan import AIReport
from app.schemas.scan import AIReportDTO
from typing import List
from datetime import datetime

router = APIRouter(prefix="/ai-report", tags=["ai-report"])

@router.get("/", response_model=List[AIReportDTO])
async def get_ai_reports(
    limit: int = 20,
    db: AsyncSession = Depends(get_db)
):
    """
    Returns the latest AI reports for live analysis.
    """
    result = await db.execute(
        select(AIReport)
        .order_by(desc(AIReport.created_at))
        .limit(limit)
    )
    reports = result.scalars().all()
    
    return [
        AIReportDTO(
            report_text=r.report_text,
            relevancy_score=r.relevancy_score,
            validity_score=r.validity_score,
            heuristics_score=r.heuristics_score
        ) for r in reports
    ]
