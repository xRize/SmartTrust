import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from app.services.scan.pipeline import ScanPipeline
from app.services.cache import InMemoryLRUCache
from app.services.billing.mock import MockBillingProvider

@pytest.mark.asyncio
@patch("app.services.scan.pipeline.GoogleSafeBrowsingProvider")
async def test_pipeline_public_access(MockGSB):
    # Free tier should NOW run Tier 2/3
    gsb_mock = MockGSB.return_value
    gsb_mock.check_url = AsyncMock(return_value=MagicMock(source="gsb", code="malware", message_i18n_key="m", severity="danger", verdict="DANGEROUS"))

    db = MagicMock()
    db.execute = AsyncMock(return_value=MagicMock(scalar_one_or_none=lambda: None))
    db.add = MagicMock()
    db.commit = AsyncMock()
    cache = InMemoryLRUCache()
    pipeline = ScanPipeline(cache, db)

    url = "https://google.com/malware"
    response = await pipeline.scan_url(url, user_id=None)

    assert response.verdict == "DANGEROUS" # GSB is now checked even for free/unauthenticated
    assert any(r.source == "gsb" for r in response.reasons)
    assert response.ai_available is True
    assert response.tier_used == "intel"

@pytest.mark.asyncio
@patch("app.services.scan.pipeline.MockBillingProvider")
async def test_pipeline_trial_tier_intel_short_circuit(MockBilling):
    # Trial tier SHOULD run Tier 2 but short-circuit Tier 3 if DANGEROUS
    billing_mock = MockBilling.return_value
    billing_mock.get_user_tier = AsyncMock(return_value="trial")
    
    db = MagicMock()
    db.execute = AsyncMock(return_value=MagicMock(scalar_one_or_none=lambda: None))
    db.add = MagicMock()
    db.commit = AsyncMock()
    cache = InMemoryLRUCache()
    pipeline = ScanPipeline(cache, db)
    
    url = "https://google.com/malware" 
    response = await pipeline.scan_url(url, user_id="user123")
    
    assert response.verdict == "DANGEROUS" # Hit GSB stub
    assert response.ai_available is True
    assert response.tier_used == "intel"
    assert any(r.source == "gsb" for r in response.reasons)

@pytest.mark.asyncio
@patch("app.services.scan.pipeline.MockBillingProvider")
@patch("app.services.scan.pipeline.OllamaProvider")
async def test_pipeline_premium_tier_ai(MockOllama, MockBilling):
    # Premium tier SHOULD run Tier 3 if T1/T2 are not DANGEROUS
    billing_mock = MockBilling.return_value
    billing_mock.get_user_tier = AsyncMock(return_value="premium")
    
    ai_mock = MockOllama.return_value
    ai_mock.classify = AsyncMock(return_value=MagicMock(
        verdict="DANGEROUS", 
        confidence=0.9, 
        rationale="AI detected phishing",
        brief_report=None,
        relevancy=0.8,
        validity=0.8,
        heuristics_score=0.8
    ))
    
    db = MagicMock()
    db.execute = AsyncMock(return_value=MagicMock(scalar_one_or_none=lambda: None))
    db.add = MagicMock()
    db.commit = AsyncMock()
    cache = InMemoryLRUCache()
    pipeline = ScanPipeline(cache, db)
    
    url = "https://google.com/safe-but-ai-thinks-not"
    response = await pipeline.scan_url(url, user_id="user123", mode_override="local", wait_for_ai=True)
    
    assert response.verdict == "DANGEROUS"
    assert response.tier_used == "ai"
    assert any(r.source == "ai" for r in response.reasons)

def test_pii_stripping():
    from app.services.ai.pii import strip_pii
    text = "Contact me at alice@example.com or call 123-456-7890. Card: 1234-5678-9012-3456"
    stripped = strip_pii(text)
    assert "alice@example.com" not in stripped
    assert "123-456-7890" not in stripped
    assert "1234-5678-9012-3456" not in stripped
    assert "[EMAIL]" in stripped
    assert "[PHONE]" in stripped
    assert "[CREDIT_CARD]" in stripped
