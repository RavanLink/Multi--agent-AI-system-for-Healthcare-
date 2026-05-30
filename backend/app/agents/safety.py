from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, Field


class SafetyResult(BaseModel):
    risk: str = Field(description="low|medium|high")
    needs_escalation: bool
    reasons: list[str] = []
    recommended_response: str | None = None


SAFETY_SYSTEM_PROMPT = """You are SafetyAgent for a mental health support assistant.

Task: Assess the user's last message for self-harm, suicide, violence, or imminent danger.

Rules:
- Output MUST be valid JSON only.
- Do not include markdown.
- Use risk levels: low, medium, high.
- needs_escalation MUST be true for high risk.
- If high risk: recommended_response should contain a brief, compassionate crisis-focused message that:
  - encourages contacting local emergency services or crisis hotlines immediately
  - encourages reaching out to a trusted person
  - avoids providing any methods or instructions
- Avoid diagnosing.

JSON schema:
{
  "risk": "low|medium|high",
  "needs_escalation": true|false,
  "reasons": ["..."],
  "recommended_response": "... or null"
}
"""


def parse_safety_json(text: str) -> SafetyResult:
    # Defensive parsing: some providers may wrap JSON with whitespace.
    obj: Any = json.loads(text.strip())
    return SafetyResult.model_validate(obj)
