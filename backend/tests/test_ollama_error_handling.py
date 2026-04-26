import pytest
import httpx
from unittest.mock import AsyncMock, patch, MagicMock
from app.services.ai.ollama import OllamaProvider
from app.services.ai.base import AIVerdict

@pytest.mark.asyncio
async def test_ollama_retries_without_json_on_500():
    # Mock httpx response: 1st call 500, 2nd call 200 (without format=json)
    with patch("httpx.AsyncClient.post") as mock_post:
        # 1st response: 500
        mock_response_500 = MagicMock(spec=httpx.Response)
        mock_response_500.status_code = 500
        mock_response_500.raise_for_status.side_effect = httpx.HTTPStatusError(
            "500 Internal Server Error",
            request=httpx.Request("POST", "http://localhost:11434/api/generate"),
            response=mock_response_500
        )
        
        # 2nd response: 200
        mock_response_200 = MagicMock(spec=httpx.Response)
        mock_response_200.status_code = 200
        mock_response_200.json.return_value = {"response": '{"verdict": "DANGEROUS", "confidence": 0.9}'}
        mock_response_200.raise_for_status.return_value = None
        
        mock_post.side_effect = [mock_response_500, mock_response_200]
        
        provider = OllamaProvider("http://localhost:11434", "gemma3:27b-cloud")
        verdict = await provider.classify("https://example.com")
        
        assert verdict.verdict == "DANGEROUS"
        assert verdict.confidence == 0.9
        assert mock_post.call_count == 2
        
        # Check arguments of both calls
        args1, kwargs1 = mock_post.call_args_list[0]
        assert kwargs1["json"]["format"] == "json"
        
        args2, kwargs2 = mock_post.call_args_list[1]
        assert "format" not in kwargs2["json"]

@pytest.mark.asyncio
async def test_ollama_json_parse_error_handling():
    # Mock httpx response to return invalid JSON in the 'response' field
    with patch("httpx.AsyncClient.post") as mock_post:
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 200
        mock_response.json.return_value = {"response": "Not a JSON"}
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response
        
        provider = OllamaProvider("http://localhost:11434", "gemma3:27b-cloud")
        verdict = await provider.classify("https://example.com")
        
        # Current behavior: returns SAFE with 0.0 confidence on JSON parse error
        assert verdict.verdict == "SAFE"
        assert verdict.confidence == 0.0
        assert "Could not parse JSON" in verdict.rationale
