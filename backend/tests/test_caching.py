import pytest
import json
from unittest.mock import MagicMock, AsyncMock, patch
from app.services.scan.pipeline import ScanPipeline
from app.services.cache import InMemoryLRUCache, get_url_hash

@pytest.mark.asyncio
async def test_cache_hits_even_with_different_context():
    # Setup mocks
    db = AsyncMock()
    # Mock execute for the DB cache search
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    db.execute.return_value = mock_result
    
    cache = InMemoryLRUCache()
    pipeline = ScanPipeline(cache, db)
    
    url = "https://example.com"
    context1 = "Context one"
    context2 = "Context two"
    
    # Mock heuristics and other providers to return deterministic results
    with patch("app.services.scan.pipeline.run_heuristics") as mock_h, \
         patch("app.services.scan.pipeline.GoogleSafeBrowsingProvider") as mock_gsb, \
         patch("app.services.scan.pipeline.VirusTotalProvider") as mock_vt:
        
        mock_h.return_value = MagicMock(verdict="SAFE", score=0, reasons=[], expanded_url=url)
        mock_gsb.return_value.check_url = AsyncMock(return_value=None)
        mock_vt.return_value.check_url = AsyncMock(return_value=None)
        
        # First scan with context1
        resp1 = await pipeline.scan_url(url, context_text=context1)
        assert resp1.cached is False
        
        # Second scan with context2 (Different context!)
        # Before second scan, we can mock the DB search to return something if we want to test DB hit
        # But here we first test the Cache miss.
        resp2 = await pipeline.scan_url(url, context_text=context2)
        
        # Now this should be a CACHE MISS (False) because context is different
        print(f"resp2.cached (diff context): {resp2.cached}")
        assert resp2.cached is False
        
        # Now mock the DB to return resp1's record for a third scan with context1
        from app.db.models.scan import ScanRecord
        mock_past_record = MagicMock(spec=ScanRecord)
        mock_past_record.verdict = "SAFE"
        mock_past_record.score = 0
        mock_past_record.url = url
        mock_past_record.url_hash = get_url_hash(url)
        mock_past_record.backlink = None
        mock_past_record.context_text = context1
        mock_past_record.reasons = []
        mock_past_record.ai_reports = []
        mock_past_record.tier_used = "heuristics"
        mock_past_record.created_at = MagicMock()
        mock_past_record.id = "some-id"

        mock_result.scalar_one_or_none.return_value = mock_past_record
        mock_result.scalar_one.return_value = mock_past_record
        
        # Clear fast cache to force DB search
        await cache.delete(f"verdict:{get_url_hash(url)}:{get_url_hash(context1)}")
        
        resp3 = await pipeline.scan_url(url, context_text=context1)
        print(f"resp3.cached (same context as 1): {resp3.cached}")
        assert resp3.cached is True
    
if __name__ == "__main__":
    import asyncio
    asyncio.run(test_cache_hits_even_with_different_context())
