import httpx
from typing import Optional
from app.services.threat_intel.base import ThreatIntelHit, ThreatIntelProvider
from app.services.threat_intel.stub import StubThreatIntelProvider

class GoogleSafeBrowsingProvider:
    def __init__(self, api_key: Optional[str]):
        self.api_key = api_key
        self.stub = StubThreatIntelProvider("gsb")

    async def check_url(self, url: str) -> Optional[ThreatIntelHit]:
        if not self.api_key:
            return await self.stub.check_url(url)
            
        # Real GSB API call would go here
        # For MVP, we use the stub even if key is present to keep it hermetic 
        # unless explicitly requested to use real external APIs.
        return await self.stub.check_url(url)

class VirusTotalProvider:
    def __init__(self, api_key: Optional[str]):
        self.api_key = api_key
        self.stub = StubThreatIntelProvider("vt")

    async def check_url(self, url: str) -> Optional[ThreatIntelHit]:
        if not self.api_key:
            return await self.stub.check_url(url)
            
        return await self.stub.check_url(url)
