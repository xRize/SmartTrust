import httpx
import json
import logging
from typing import Optional
from app.services.ai.base import AIVerdict, parse_ai_json
from app.services.ai.prompt import get_classification_prompt

logger = logging.getLogger(__name__)

class OllamaProvider:
    def __init__(self, base_url: str, model: str):
        self.base_url = base_url
        self.model = model

    async def classify(self, url: str, context: Optional[str] = None, backlink: Optional[str] = None, num_ctx: int = 4096) -> AIVerdict:
        prompt = get_classification_prompt(url, context, backlink)
        logger.debug(f"Ollama classification start for {url} using model {self.model} with num_ctx={num_ctx}")
        
        last_error = None
        # Try with JSON format first, then without if it fails
        for use_json_format in [True, False]:
            try:
                async with httpx.AsyncClient() as client:
                    payload = {
                        "model": self.model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "num_ctx": num_ctx
                        }
                    }
                    if use_json_format:
                        payload["format"] = "json"
                        
                    response = await client.post(
                        f"{self.base_url}/api/generate",
                        json=payload,
                        timeout=45.0 # Increased timeout
                    )
                    response.raise_for_status()
                    data = response.json()
                    raw_response = data.get("response", "{}")
                    logger.debug(f"Ollama raw response (json_format={use_json_format}): {raw_response}")
                    result = parse_ai_json(raw_response)
                    
                    return AIVerdict(
                        verdict=result.get("verdict", "SAFE"),
                        confidence=result.get("confidence", 0.5),
                        rationale=result.get("rationale", "AI analysis completed."),
                        relevancy=result.get("relevancy"),
                        validity=result.get("validity"),
                        heuristics_score=result.get("heuristics_score"),
                        brief_report=result.get("brief_report")
                    )
            except Exception as e:
                last_error = str(e)
                logger.warning(f"Ollama attempt (json_format={use_json_format}) failed: {last_error}")
                if not use_json_format: # If even the non-JSON attempt fails, we stop
                    break
        
        # Fallback if all attempts fail
        logger.error(f"Ollama classification failed after all attempts: {last_error}")
        return AIVerdict(
            verdict="SAFE",
            confidence=0.0,
            rationale=f"AI analysis failed: {last_error}"
        )

    async def list_models(self) -> list[str]:
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.base_url}/api/tags", timeout=5.0)
                response.raise_for_status()
                data = response.json()
                return [m["name"] for m in data.get("models", [])]
        except Exception:
            return []
