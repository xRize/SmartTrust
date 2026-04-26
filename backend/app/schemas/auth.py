"""Auth-related Pydantic DTOs."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, AfterValidator
from typing import Annotated
import re

EMAIL_REGEX = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z0-9-.]+$"

def normalize_email(v: str) -> str:
    return v.lower()

# Lenient email type that allows .local and other reserved TLDs
EmailStrLenient = Annotated[
    str, 
    Field(pattern=EMAIL_REGEX), 
    AfterValidator(normalize_email)
]


class SignupRequest(BaseModel):
    email: EmailStrLenient
    password: str = Field(min_length=8, max_length=128)
    org_name: str | None = None  # create an org and become admin, optional


class LoginRequest(BaseModel):
    email: EmailStrLenient
    password: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class UserOut(BaseModel):
    id: str
    email: EmailStrLenient
    role: str
    org_id: str | None
    ai_mode: str
    locale: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
