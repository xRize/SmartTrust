"""Shared helpers: URL normalization + Reason dataclass."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Literal
from urllib.parse import urlparse, urlunparse

Severity = Literal["info", "warn", "danger"]
Source = Literal["heuristics", "gsb", "vt", "ai"]


@dataclass
class Reason:
    source: Source
    code: str
    message_i18n_key: str
    severity: Severity = "info"
    detail: str | None = None


@dataclass
class HeuristicResult:
    score: int = 0  # 0-100; higher = more suspicious
    reasons: list[Reason] = field(default_factory=list)
    resolved_url: str | None = None  # set if shortener was expanded

    def verdict(self) -> Literal["SAFE", "SUSPICIOUS", "DANGEROUS"]:
        if self.score >= 70:
            return "DANGEROUS"
        if self.score >= 30:
            return "SUSPICIOUS"
        return "SAFE"


def normalize_url(url: str) -> str:
    """Lowercase scheme+host, strip default ports, trim fragment."""
    p = urlparse(url.strip())
    scheme = (p.scheme or "http").lower()
    netloc = p.hostname or ""
    netloc = netloc.lower()
    if p.port and not (
        (scheme == "http" and p.port == 80) or (scheme == "https" and p.port == 443)
    ):
        netloc = f"{netloc}:{p.port}"
    return urlunparse((scheme, netloc, p.path or "/", p.params, p.query, ""))


def url_hash(url: str) -> str:
    return hashlib.sha256(normalize_url(url).encode("utf-8")).hexdigest()


def get_host(url: str) -> str:
    return (urlparse(url).hostname or "").lower()
