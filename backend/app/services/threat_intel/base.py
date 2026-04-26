from typing import Protocol, List, Optional
from dataclasses import dataclass

@dataclass
class ThreatIntelHit:
    source: str  # "gsb", "vt", etc.
    verdict: str  # "SAFE", "SUSPICIOUS", "DANGEROUS"
    code: str
    message_i18n_key: str
    severity: str

class ThreatIntelProvider(Protocol):
    async def check_url(self, url: str) -> Optional[ThreatIntelHit]: ...
