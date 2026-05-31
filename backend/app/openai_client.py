from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse

from openai import OpenAI

from .settings import get_settings


def _normalize_base_url(raw: str) -> str:
    """Normalize user-provided base URL for OpenAI-compatible servers.

    Accepts values like:
    - https://host
    - https://host/
    - https://host/v1
    - https://host/v1/

    Returns a base_url suitable for the OpenAI SDK.
    """
    raw = raw.strip().rstrip("/")
    if not raw:
        return raw

    # If user passed .../v1 already, keep it.
    if raw.endswith("/v1"):
        return raw

    parsed = urlparse(raw)
    if parsed.scheme and parsed.netloc:
        return f"{raw}/v1"

    # If it's not a valid URL, return as-is; the SDK will raise a clear error.
    return raw


@dataclass(frozen=True)
class OpenAIClientBundle:
    client: OpenAI
    base_url: str


def get_openai_client() -> OpenAIClientBundle:
    s = get_settings()
    if not s.OPENAI_BASE_URL:
        raise ValueError("OPENAI_BASE_URL is not set")
    if not s.OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY is not set")

    base_url = _normalize_base_url(s.OPENAI_BASE_URL)
    client = OpenAI(api_key=s.OPENAI_API_KEY, base_url=base_url)
    return OpenAIClientBundle(client=client, base_url=base_url)


def create_openai_client(*, base_url: str, api_key: str) -> OpenAIClientBundle:
    if not base_url:
        raise ValueError("base_url is required")
    if not api_key:
        raise ValueError("api_key is required")

    normalized_base_url = _normalize_base_url(base_url)
    client = OpenAI(api_key=api_key, base_url=normalized_base_url)
    return OpenAIClientBundle(client=client, base_url=normalized_base_url)
