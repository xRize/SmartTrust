from typing import Protocol, Literal

Tier = Literal["free", "trial", "premium"]

class BillingProvider(Protocol):
    async def get_user_tier(self, user_id: str) -> Tier: ...
    async def upgrade_user(self, user_id: str, tier: Tier) -> None: ...
