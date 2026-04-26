from typing import Protocol, Optional, Literal
from dataclasses import dataclass
import json
import re

@dataclass
class AIVerdict:
    verdict: Literal["SAFE", "SUSPICIOUS", "DANGEROUS"]
    confidence: float
    rationale: str
    relevancy: float | None = None
    validity: float | None = None
    heuristics_score: float | None = None
    brief_report: str | None = None

def parse_ai_json(content: str) -> dict:
    """Robustly parse JSON from AI response, handling markdown blocks and extra text."""
    # 1. Try direct parse
    content = content.strip()
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass
    
    # 2. Try to find JSON in markdown blocks
    match = re.search(r"```(?:json)?\s+(.*?)\s+```", content, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
            
    # 3. Try to find the first '{' and last '}'
    start = content.find('{')
    end = content.rfind('}')
    if start != -1 and end != -1:
        try:
            return json.loads(content[start:end+1])
        except json.JSONDecodeError:
            pass
            
    raise ValueError(f"Could not parse JSON from AI response: {content[:100]}...")

class LLMProvider(Protocol):
    async def classify(self, url: str, context: Optional[str] = None, backlink: Optional[str] = None, num_ctx: int = 4096) -> AIVerdict: ...
