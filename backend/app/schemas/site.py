"""Site / whitelist DTOs."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class SiteIn(BaseModel):
    domain: str = Field(min_length=1, max_length=255)
    enabled: bool = True


class SiteOut(BaseModel):
    id: str
    domain: str
    enabled: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class WhitelistIn(BaseModel):
    domain: str = Field(min_length=1, max_length=255)
    note: str | None = None


class WhitelistOut(BaseModel):
    id: str
    domain: str
    note: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
