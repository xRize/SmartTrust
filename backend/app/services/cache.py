import hashlib
import json
from typing import Optional, Protocol, Any
from redis.asyncio import Redis
import collections

class CacheBackend(Protocol):
    async def get(self, key: str) -> Optional[str]: ...
    async def set(self, key: str, value: str, expire: int = 86400) -> None: ...
    async def delete(self, key: str) -> None: ...

class RedisCache:
    def __init__(self, redis_url: str):
        self.redis = Redis.from_url(redis_url, decode_responses=True)

    async def get(self, key: str) -> Optional[str]:
        return await self.redis.get(key)

    async def set(self, key: str, value: str, expire: int = 86400) -> None:
        await self.redis.set(key, value, ex=expire)

    async def delete(self, key: str) -> None:
        await self.redis.delete(key)

class InMemoryLRUCache:
    def __init__(self, capacity: int = 1000):
        self.capacity = capacity
        self.cache = collections.OrderedDict()

    async def get(self, key: str) -> Optional[str]:
        if key not in self.cache:
            return None
        self.cache.move_to_end(key)
        return self.cache[key]

    async def set(self, key: str, value: str, expire: int = 86400) -> None:
        # Simple implementation, doesn't actually handle expire for now
        # but could be added with timestamps if needed.
        if key in self.cache:
            self.cache.move_to_end(key)
        self.cache[key] = value
        if len(self.cache) > self.capacity:
            self.cache.popitem(last=False)

    async def delete(self, key: str) -> None:
        if key in self.cache:
            del self.cache[key]

def get_url_hash(url: str) -> str:
    """Returns a SHA-256 hash of the normalized URL."""
    normalized = url.strip().lower()
    return hashlib.sha256(normalized.encode()).hexdigest()
