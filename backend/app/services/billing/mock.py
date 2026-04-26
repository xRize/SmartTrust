from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.subscription import Subscription
from app.services.billing.base import Tier

class MockBillingProvider:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_tier(self, user_id: str) -> Tier:
        query = select(Subscription).where(Subscription.user_id == user_id)
        result = await self.db.execute(query)
        sub = result.scalar_one_or_none()
        if not sub:
            return "free"
        return sub.tier

    async def upgrade_user(self, user_id: str, tier: Tier) -> None:
        query = select(Subscription).where(Subscription.user_id == user_id)
        result = await self.db.execute(query)
        sub = result.scalar_one_or_none()
        if sub:
            sub.tier = tier
        else:
            sub = Subscription(user_id=user_id, tier=tier)
            self.db.add(sub)
        await self.db.commit()
