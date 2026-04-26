import hashlib
from typing import Optional
from app.services.threat_intel.base import ThreatIntelHit

class StubThreatIntelProvider:
    def __init__(self, name: str):
        self.name = name

    async def check_url(self, url: str) -> Optional[ThreatIntelHit]:
        # Use URL hash to return deterministic hits for testing
        url_hash = hashlib.sha256(url.encode()).hexdigest()
        
        # example.com/malware -> DANGEROUS
        if "malware" in url:
            return ThreatIntelHit(
                source=self.name,
                verdict="DANGEROUS",
                code=f"{self.name}_malware",
                message_i18n_key=f"reason_{self.name}_malware",
                severity="danger"
            )
            
        # example.com/phishing -> SUSPICIOUS
        if "phishing" in url:
            return ThreatIntelHit(
                source=self.name,
                verdict="SUSPICIOUS",
                code=f"{self.name}_phishing",
                message_i18n_key=f"reason_{self.name}_phishing",
                severity="warn"
            )
            
        return None
