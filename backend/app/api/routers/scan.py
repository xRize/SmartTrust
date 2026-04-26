from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import HttpUrl

from app.core.security import get_current_user, get_current_user_optional
from app.db.session import get_db
from app.db.models.user import User
from app.schemas.scan import ScanRequest, ScanBatchRequest, VerdictResponse
from app.services.scan.pipeline import ScanPipeline
from app.services.cache import RedisCache, InMemoryLRUCache, CacheBackend
from app.core.config import get_settings
from app.services.ai.ollama import OllamaProvider
from app.services.ai.openai_compat import OpenAICompatibleProvider
from app.core.notifications import manager

router = APIRouter(prefix="/scan", tags=["scan"])

# Global cache instance (shared across requests)
# In a real app, this would be a dependency.
_cache: CacheBackend | None = None

def get_cache() -> CacheBackend:
    global _cache
    settings = get_settings()
    if _cache is None:
        if settings.redis_url:
            _cache = RedisCache(settings.redis_url)
        else:
            _cache = InMemoryLRUCache()
    return _cache

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # We can receive messages if needed, but for now we just keep connection open
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

@router.get("/models")
async def list_available_models():
    settings = get_settings()
    ollama = OllamaProvider(settings.ollama_base_url, settings.ollama_model)
    openai = OpenAICompatibleProvider(settings.openai_base_url, settings.openai_api_key or "", settings.openai_model)
    
    ollama_models = await ollama.list_models()
    openai_models = await openai.list_models()
    
    return {
        "local": ollama_models,
        "cloud": openai_models
    }

@router.post("/", response_model=VerdictResponse)
async def scan_url(
    request: ScanRequest,
    current_user: User | None = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
    cache: CacheBackend = Depends(get_cache)
):
    pipeline = ScanPipeline(cache, db)
    user_id = str(current_user.id) if current_user else None
    return await pipeline.scan_url(
        str(request.url), 
        user_id=user_id,
        context_text=request.context_text,
        backlink=str(request.backlink) if request.backlink else None,
        mode_override=request.mode,
        model_override=request.model,
        num_ctx=request.num_ctx,
        wait_for_ai=request.wait_for_ai
    )

@router.post("/batch", response_model=List[VerdictResponse])
async def scan_batch(
    request: ScanBatchRequest,
    current_user: User | None = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
    cache: CacheBackend = Depends(get_cache)
):
    if len(request.urls) > 50:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Batch size too large. Maximum 50 URLs allowed."
        )
        
    pipeline = ScanPipeline(cache, db)
    user_id = str(current_user.id) if current_user else None
    return await pipeline.scan_batch(
        [str(url) for url in request.urls],
        user_id=user_id,
        backlink=str(request.backlink) if request.backlink else None,
        mode_override=request.mode,
        model_override=request.model,
        num_agents=request.num_agents,
        num_ctx=request.num_ctx
    )
