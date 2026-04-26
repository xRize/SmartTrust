from typing import Set

# A curated list of TLDs often used for malicious purposes or that are just inherently suspicious in certain contexts.
# This list can be expanded.
SUSPICIOUS_TLDS: Set[str] = {
    "zip",
    "mov",
    "top",
    "xyz",
    "bid",
    "stream",
    "win",
    "men",
    "icu",
    "gdn",
    "monster",
    "accountant",
    "cricket",
    "date",
    "faith",
    "loan",
    "party",
    "racing",
    "review",
    "science",
    "trade",
    "webcam",
}

def is_suspicious_tld(domain: str) -> bool:
    """Checks if the domain ends with a suspicious TLD."""
    parts = domain.lower().split(".")
    if len(parts) < 2:
        return False
    tld = parts[-1]
    return tld in SUSPICIOUS_TLDS
