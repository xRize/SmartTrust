"""Scan, Verdict reason, and Threat event models."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class ScanRecord(Base):
    __tablename__ = "scan_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    org_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("organizations.id"), nullable=True, index=True)
    url_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    backlink: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    context_text: Mapped[str | None] = mapped_column(String(4096), nullable=True)
    verdict: Mapped[str] = mapped_column(String(16), nullable=False)  # SAFE|SUSPICIOUS|DANGEROUS
    score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    tier_used: Mapped[str] = mapped_column(String(16), default="heuristics", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

    reasons: Mapped[list["VerdictReason"]] = relationship(
        "VerdictReason", back_populates="scan", cascade="all, delete-orphan"
    )
    ai_reports: Mapped[list["AIReport"]] = relationship(
        "AIReport", back_populates="scan", cascade="all, delete-orphan"
    )


class VerdictReason(Base):
    __tablename__ = "verdict_reasons"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    scan_id: Mapped[str] = mapped_column(String(36), ForeignKey("scan_records.id"), nullable=False, index=True)
    source: Mapped[str] = mapped_column(String(16), nullable=False)  # heuristics|gsb|vt|ai
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    message_i18n_key: Mapped[str] = mapped_column(String(128), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), default="info", nullable=False)  # info|warn|danger
    detail: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    scan: Mapped[ScanRecord] = relationship("ScanRecord", back_populates="reasons")


class AIReport(Base):
    __tablename__ = "ai_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    scan_id: Mapped[str] = mapped_column(String(36), ForeignKey("scan_records.id"), nullable=False, index=True)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    report_text: Mapped[str] = mapped_column(String(4096), nullable=False)
    relevancy_score: Mapped[float | None] = mapped_column(nullable=True)
    validity_score: Mapped[float | None] = mapped_column(nullable=True)
    heuristics_score: Mapped[float | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

    scan: Mapped[ScanRecord] = relationship("ScanRecord", back_populates="ai_reports")


class ThreatEvent(Base):
    __tablename__ = "threat_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    org_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("organizations.id"), nullable=True, index=True)
    scan_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("scan_records.id"), nullable=True)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    verdict: Mapped[str] = mapped_column(String(16), nullable=False)
    score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
