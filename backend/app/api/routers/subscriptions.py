from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from app.core.security import get_current_user
from app.db.session import get_db
from app.db.models.user import User
from app.services.billing.mock import MockBillingProvider, Tier

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])

class UpgradeRequest(BaseModel):
    tier: Tier

@router.post("/mock-upgrade", status_code=status.HTTP_200_OK)
async def mock_upgrade(
    request: UpgradeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    billing = MockBillingProvider(db)
    await billing.upgrade_user(str(current_user.id), request.tier)
    return {"status": "success", "tier": request.tier}
