import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.services.scan.pipeline import ScanPipeline
from app.services.ai.ollama import OllamaProvider
from app.services.cache import InMemoryLRUCache

@pytest.mark.asyncio
async def test_ollama_num_ctx():
    # Mock httpx response for Ollama
    with patch("httpx.AsyncClient.post") as mock_post:
        mock_post.return_value = AsyncMock(
            status_code=200,
            json=lambda: {"response": '{"verdict": "SAFE", "confidence": 0.9, "rationale": "Test"}'},
            raise_for_status=lambda: None
        )
        
        provider = OllamaProvider("http://localhost:11434", "llama3")
        await provider.classify("http://example.com")
        
        # Verify that num_ctx was passed in options
        args, kwargs = mock_post.call_args
        json_payload = kwargs.get("json")
        assert json_payload["options"]["num_ctx"] == 4096

@pytest.mark.asyncio
async def test_scan_batch_parallel():
    db = MagicMock()
    db.add = MagicMock()
    db.commit = AsyncMock()
    cache = InMemoryLRUCache()
    pipeline = ScanPipeline(cache, db)
    urls = ["http://example1.com", "http://example2.com", "http://example3.com"]
    
    # Mock scan_url to see if it's called correctly
    with patch("app.services.scan.pipeline.ScanPipeline.scan_url", new_callable=AsyncMock) as mock_scan:
        mock_scan.return_value = MagicMock() # Return something that looks like VerdictResponse
        
        results = await pipeline.scan_batch(urls, num_agents=2)
        
        assert len(results) == 3
        assert mock_scan.call_count == 3

@pytest.mark.asyncio
async def test_batch_api_endpoint(client):
    # Mocking the pipeline to avoid real external calls
    with patch("app.services.scan.pipeline.ScanPipeline.scan_batch") as mock_batch:
        mock_batch.return_value = []
        
        # Signup and login to get token
        await client.post("/auth/signup", json={"email": "batch@example.com", "password": "password123"})
        login_res = await client.post("/auth/login", json={"email": "batch@example.com", "password": "password123"})
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        response = await client.post(
            "/scan/batch",
            json={
                "urls": ["http://test1.com", "http://test2.com"],
                "num_agents": 5
            },
            headers=headers
        )
        
        assert response.status_code == 200
        mock_batch.assert_called_once()
        args, kwargs = mock_batch.call_args
        assert kwargs["num_agents"] == 5
