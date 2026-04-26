import httpx
import json
import logging
from typing import Optional
from app.services.ai.base import AIVerdict, parse_ai_json
from app.services.ai.prompt import get_classification_prompt

logger = logging.getLogger(__name__)

class OpenAICompatibleProvider:
    def __init__(self, base_url: str, api_key: str, model: str):
        self.base_url = base_url
        self.api_key = api_key
        self.model = model

    async def classify(self, url: str, context: Optional[str] = None, backlink: Optional[str] = None, num_ctx: int = 4096) -> AIVerdict:
        if not self.api_key:
            logger.warning("No API key provided for OpenAI provider")
            return AIVerdict(verdict="SAFE", confidence=0.0, rationale="No API key provided for AI.")
            
        prompt = get_classification_prompt(url, context, backlink)
        logger.debug(f"OpenAI classification start for {url} using model {self.model}")
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "model": self.model,
                        "messages": [{"role": "user", "content": prompt}],
                        "response_format": {"type": "json_object"},
                        "max_tokens": 1000
                    },
                    timeout=30.0
                )
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                logger.debug(f"OpenAI raw content: {content}")
                result = parse_ai_json(content)
                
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
            logger.error(f"OpenAI classification failed: {str(e)}")
            return AIVerdict(
                verdict="SAFE",
                confidence=0.0,
                rationale=f"AI analysis failed: {str(e)}"
            )

    async def list_models(self) -> list[str]:
        if not self.api_key:
            return ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"]
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/models",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    timeout=5.0
                )
                response.raise_for_status()
                data = response.json()
                # Return GPT models or all if none match
                models = [m["id"] for m in data.get("data", []) if "gpt" in m["id"]]
                return models if models else [m["id"] for m in data.get("data", [])[:10]]
        except Exception:
            return ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"]
