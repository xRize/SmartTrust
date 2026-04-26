import pytest
from unittest.mock import MagicMock, AsyncMock
from app.services.scan.pipeline import ScanPipeline
from app.services.cache import InMemoryLRUCache

@pytest.mark.asyncio
async def test_pipeline_scan_new_url():
    # Mock DB session
    db = MagicMock()
    db.execute = AsyncMock(return_value=MagicMock(scalar_one_or_none=lambda: None))
    db.add = MagicMock()
    db.commit = AsyncMock()
    
    # Use real in-memory cache for simplicity
    cache = InMemoryLRUCache()
    
    pipeline = ScanPipeline(cache, db)
    url = "https://google.com"
    
    response = await pipeline.scan_url(url)
    
    assert response.url == url
    assert response.verdict == "SAFE"
    assert response.cached is False
    assert db.add.called
    assert db.commit.called
    
    # Check if cached
    from app.services.cache import get_url_hash
    context_hash = get_url_hash("")
    cached_val = await cache.get(f"verdict:{response.url_hash}:{context_hash}")
    assert cached_val is not None

@pytest.mark.asyncio
async def test_pipeline_cache_hit():
    db = MagicMock()
    db.execute = AsyncMock(return_value=MagicMock(scalar_one_or_none=lambda: None))
    db.add = MagicMock()
    db.commit = AsyncMock()
    cache = InMemoryLRUCache()
    pipeline = ScanPipeline(cache, db)
    
    url = "https://google.com"
    
    # First scan
    await pipeline.scan_url(url)
    db.add.reset_mock()
    db.commit.reset_mock()
    
    # Second scan
    response = await pipeline.scan_url(url)
    
    assert response.cached is True
    assert db.add.called is False
    assert db.commit.called is False

@pytest.mark.asyncio
async def test_pipeline_suspicious():
    db = MagicMock()
    db.execute = AsyncMock(return_value=MagicMock(scalar_one_or_none=lambda: None))
    db.add = MagicMock()
    db.commit = AsyncMock()
    cache = InMemoryLRUCache()
    pipeline = ScanPipeline(cache, db)
    
    url = "https://login.zip"
    response = await pipeline.scan_url(url)

    # Heuristics see it as SUSPICIOUS, but AI might see it as DANGEROUS
    # Now that AI is public, we expect it to be DANGEROUS or SUSPICIOUS
    assert response.verdict in ["SUSPICIOUS", "DANGEROUS"]
    assert any(r.code == "suspicious_tld" for r in response.reasons)
