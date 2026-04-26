"""Application settings (Pydantic v2)."""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="ST_", extra="ignore")

    # App
    app_name: str = "SmartTrust"
    env: Literal["dev", "test", "prod"] = "dev"
    debug: bool = True

    # Database: default to local SQLite (async) for dev/tests
    database_url: str = "sqlite+aiosqlite:///./smarttrust.db"

    # Security / JWT
    jwt_secret: str = "change-me-in-prod-please-change-me-in-prod"
    jwt_algorithm: str = "HS256"
    access_token_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 7

    # CORS (comma-separated)
    cors_origins: str = (
        "http://localhost:5173,"
        "http://127.0.0.1:5173,"
        "chrome-extension://*"
    )

    # Cache
    redis_url: str | None = None  # if None -> in-memory LRU
    cache_ttl_seconds: int = 24 * 3600

    # External providers (optional)
    gsb_api_key: str | None = None
    virustotal_api_key: str | None = None

    # AI providers
    ollama_base_url: str = "http://localhost:11434"
    # Change to preferred Ollama model, such as gemma3:27b-cloud, llama3.2:1b
    ollama_model: str = "gemma3:27b-cloud"
    openai_base_url: str = "https://api.openai.com/v1"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"

    # Seed admin on startup
    seed_admin: bool = True
    seed_admin_email: str = "admin@smarttrust.local"
    seed_admin_password: str = "admin12345"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
