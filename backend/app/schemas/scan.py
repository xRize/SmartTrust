"""Scan request/response DTOs."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl

Verdict = Literal["SAFE", "SUSPICIOUS", "DANGEROUS"]


class ReasonDTO(BaseModel):
    source: Literal["heuristics", "gsb", "vt", "ai"]
    code: str
    message_i18n_key: str
    severity: Literal["info", "warn", "danger"]
    detail: str | None = None


class AIReportDTO(BaseModel):
    report_text: str
    relevancy_score: float | None = None
    validity_score: float | None = None
    heuristics_score: float | None = None


class ScanRequest(BaseModel):
    url: HttpUrl
    context_text: str | None = None
    backlink: HttpUrl | None = None
    mode: Literal["local", "cloud"] | None = None
    model: str | None = None
    num_ctx: int | None = Field(default=None, ge=128, le=32768)
    wait_for_ai: bool = False


class ScanBatchRequest(BaseModel):
    urls: list[HttpUrl] = Field(min_length=1, max_length=50)
    backlink: HttpUrl | None = None
    mode: Literal["local", "cloud"] | None = None
    model: str | None = None
    num_agents: int = Field(default=1, ge=1, le=10)
    num_ctx: int | None = Field(default=None, ge=128, le=32768)


class VerdictResponse(BaseModel):
    url: str
    url_hash: str
    backlink: str | None = None
    verdict: Verdict
    score: int
    reasons: list[ReasonDTO]
    ai_available: bool = False
    cached: bool = False
    tier_used: Literal["heuristics", "intel", "ai"] = "heuristics"
    resolved_url: str | None = None
    timestamp: datetime = Field(default_factory=datetime.now)
    risk_color: str = "#2ecc71"  # Default safe green
    threat_level: str = "Low"
    ai_status: Literal["not_started", "pending", "completed", "failed"] = "completed"
    ai_report: AIReportDTO | None = None

    @staticmethod
    def get_risk_metadata(verdict: str, score: int) -> tuple[str, str]:
        if verdict == "DANGEROUS" or score >= 70:
            return "#e74c3c", "High"  # Red
        if verdict == "SUSPICIOUS" or score >= 30:
            return "#f39c12", "Medium"  # Orange/Yellow
        return "#2ecc71", "Low"  # Green


class HistoryItem(BaseModel):
    id: str
    url: str
    verdict: Verdict
    score: int
    tier_used: str
    created_at: datetime

    model_config = {"from_attributes": True}
