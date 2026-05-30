from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

from .openai_client import get_openai_client
from .settings import get_settings


@dataclass
class ModelCache:
    fetched_at: float
    models: list[dict[str, Any]]


_cache: ModelCache | None = None


def _is_cache_valid(now: float) -> bool:
    if _cache is None:
        return False
    s = get_settings()
    return (now - _cache.fetched_at) <= float(s.MODEL_CACHE_TTL_SECONDS)


def list_models(force_refresh: bool = False) -> list[dict[str, Any]]:
    global _cache

    now = time.time()
    if not force_refresh and _is_cache_valid(now):
        return _cache.models

    bundle = get_openai_client()
    # OpenAI SDK returns a page object; convert to plain dicts.
    resp = bundle.client.models.list()
    models: list[dict[str, Any]] = []
    for m in resp.data:
        d = m.model_dump() if hasattr(m, "model_dump") else dict(m)
        models.append(d)

    _cache = ModelCache(fetched_at=now, models=models)
    return models


def list_model_ids(force_refresh: bool = False) -> list[str]:
    models = list_models(force_refresh=force_refresh)
    out: list[str] = []
    for m in models:
        mid = m.get("id")
        if isinstance(mid, str) and mid:
            out.append(mid)
    # Keep stable ordering
    return sorted(set(out))
