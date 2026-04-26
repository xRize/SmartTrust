from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
import os

from app.db.session import get_db
from app.db.models.user import User
from app.db.models.subscription import Subscription
from app.schemas.auth import UserOut

router = APIRouter(prefix="/admin", tags=["admin"])

# Get the path to the templates directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

class UserWithSubscription(UserOut):
    tier: str

@router.get("/users", response_model=List[UserWithSubscription])
async def list_users(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(User, Subscription.tier)
        .outerjoin(Subscription, User.id == Subscription.user_id)
    )
    users = []
    for user, tier in result.all():
        u_dict = UserOut.model_validate(user).model_dump()
        u_dict["tier"] = tier or "free"
        users.append(UserWithSubscription(**u_dict))
    
    if "text/html" in request.headers.get("accept", ""):
        users_data = [u.model_dump() for u in users]
        return templates.TemplateResponse(
            request=request,
            name="admin_users.html", 
            context={"users": users_data}
        )
    
    return users

@router.post("/users/{user_id}/upgrade")
async def upgrade_user(
    user_id: str,
    tier: str = "premium",
    db: AsyncSession = Depends(get_db)
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    sub = (await db.execute(select(Subscription).where(Subscription.user_id == user_id))).scalar_one_or_none()
    if not sub:
        sub = Subscription(user_id=user_id, tier=tier)
        db.add(sub)
    else:
        sub.tier = tier
    
    await db.commit()
    return {"status": "success", "user_id": user_id, "tier": tier}
