from dataclasses import dataclass, field
from typing import List
from urllib.parse import urlparse

from app.services.heuristics.tlds import is_suspicious_tld
from app.services.heuristics.typosquat import check_typosquatting
from app.services.heuristics.homoglyph import is_homoglyph
from app.services.heuristics.shortener import expand_url

@dataclass
class HeuristicReason:
    code: str
    message_i18n_key: str
    severity: str  # "info", "warn", "danger"

@dataclass
class HeuristicResult:
    verdict: str  # "SAFE", "SUSPICIOUS", "DANGEROUS"
    score: int  # 0-100
    reasons: List[HeuristicReason] = field(default_factory=list)
    expanded_url: str | None = None

async def run_heuristics(url: str) -> HeuristicResult:
    reasons = []
    score = 0
    verdict = "SAFE"
    
    parsed = urlparse(url)
    domain = parsed.netloc
    
    # 1. URL Shortener Expansion
    expanded_url = await expand_url(url)
    if expanded_url:
        reasons.append(HeuristicReason(
            code="url_shortener",
            message_i18n_key="reason_url_shortener",
            severity="info"
        ))
        # If expanded, we should ideally run heuristics on the expanded URL too,
        # but for Tier-1 let's keep it simple or call recursively once.
        # For now, let's just proceed with the original domain analysis 
        # and maybe the expanded domain analysis.
        expanded_parsed = urlparse(expanded_url)
        domain = expanded_parsed.netloc

    # 2. Typosquatting
    matched_brand = check_typosquatting(domain)
    if matched_brand:
        reasons.append(HeuristicReason(
            code="typosquatting",
            message_i18n_key="reason_typosquatting",
            severity="warn"
        ))
        score += 40
        verdict = "SUSPICIOUS"

    # 3. Homoglyph/Punycode
    if is_homoglyph(domain):
        reasons.append(HeuristicReason(
            code="homoglyph",
            message_i18n_key="reason_homoglyph",
            severity="danger"
        ))
        score += 70
        verdict = "DANGEROUS"

    # 4. Suspicious TLD
    if is_suspicious_tld(domain):
        reasons.append(HeuristicReason(
            code="suspicious_tld",
            message_i18n_key="reason_suspicious_tld",
            severity="warn"
        ))
        score += 30
        if verdict == "SAFE":
            verdict = "SUSPICIOUS"

    # Final score capping and verdict adjustment
    score = min(score, 100)
    if score >= 70:
        verdict = "DANGEROUS"
    elif score >= 30:
        verdict = "SUSPICIOUS"
        
    return HeuristicResult(
        verdict=verdict,
        score=score,
        reasons=reasons,
        expanded_url=expanded_url
    )
