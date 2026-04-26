import pytest
from unittest.mock import AsyncMock, patch, ANY
from app.services.ai.base import AIVerdict

@pytest.mark.asyncio
async def test_list_models_endpoint(client):
    with patch("app.services.ai.ollama.OllamaProvider.list_models", new_callable=AsyncMock) as mock_ollama:
        mock_ollama.return_value = ["llama3", "gemma"]
        
        response = await client.get("/scan/models")
        assert response.status_code == 200
        data = response.json()
        assert "local" in data
        assert "cloud" in data
        assert "llama3" in data["local"]
        assert "gpt-4o-mini" in data["cloud"]

@pytest.mark.asyncio
@patch("app.services.scan.pipeline.MockBillingProvider")
@patch("app.services.scan.pipeline.OllamaProvider")
@patch("app.services.scan.pipeline.OpenAICompatibleProvider")
async def test_scan_with_model_selection(MockOpenAI, MockOllama, MockBilling, client):
    # Setup mocks
    billing_mock = MockBilling.return_value
    billing_mock.get_user_tier = AsyncMock(return_value="premium")
    
    ollama_mock = MockOllama.return_value
    ollama_mock.classify = AsyncMock(return_value=AIVerdict(verdict="SAFE", confidence=0.9, rationale="ok"))
    
    openai_mock = MockOpenAI.return_value
    openai_mock.classify = AsyncMock(return_value=AIVerdict(verdict="SAFE", confidence=0.9, rationale="ok"))

    # Login to get token
    await client.post("/auth/signup", json={"email": "test@example.com", "password": "password123"})
    login_res = await client.post("/auth/login", json={"email": "test@example.com", "password": "password123"})
    assert login_res.status_code == 200, login_res.json()
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Test local mode with specific model
    await client.post("/scan/", json={
        "url": "https://example.com",
        "mode": "local",
        "model": "custom-ollama-model"
    }, headers=headers)
    
    import asyncio
    await asyncio.sleep(0.1) # Give background task time
    
    MockOllama.assert_called_with(ANY, "custom-ollama-model")

    # Test cloud mode with specific model
    await client.post("/scan/", json={
        "url": "https://different-url.com",
        "mode": "cloud",
        "model": "gpt-4-turbo"
    }, headers=headers)
    
    await asyncio.sleep(0.1)
    
    MockOpenAI.assert_called_with(ANY, ANY, "gpt-4-turbo")
