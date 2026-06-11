from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="", case_sensitive=False, env_file=".env", env_file_encoding="utf-8")

    OPENAI_BASE_URL: str = ""
    OPENAI_API_KEY: str = ""
    OPENAI_DEFAULT_MODEL: str = ""

    # Model listing cache
    MODEL_CACHE_TTL_SECONDS: int = 120


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
