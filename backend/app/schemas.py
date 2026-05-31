from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str


class AppChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1)
    model: str | None = None
    base_url: str | None = None
    api_key: str | None = None
    temperature: float | None = None


class AppChatResponse(BaseModel):
    assistant_message: str
    risk: Literal["low", "medium", "high"]
    triage_tags: list[str]
    used_model: str
    trace_id: str


class ModelFetchRequest(BaseModel):
    base_url: str
    api_key: str


class OpenAIChatCompletionsRequest(BaseModel):
    model: str
    messages: list[dict[str, Any]]
    temperature: float | None = None
    max_tokens: int | None = None
