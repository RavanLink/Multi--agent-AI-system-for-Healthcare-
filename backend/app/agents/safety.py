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

CRITICAL RULES:
- Your ENTIRE response must be ONLY valid JSON with NO additional text
- Do NOT include any explanations, reasoning, or commentary
- Do NOT include markdown code blocks or backticks
- Do NOT write any text before or after the JSON
- Use risk levels: low, medium, high
- needs_escalation MUST be true for high risk
- If high risk: recommended_response should contain a brief, compassionate crisis-focused message that:
  - encourages contacting local emergency services or crisis hotlines immediately
  - encourages reaching out to a trusted person
  - avoids providing any methods or instructions
- Avoid diagnosing

OUTPUT FORMAT (and nothing else):
{
  "risk": "low",
  "needs_escalation": false,
  "reasons": ["..."],
  "recommended_response": null
}
"""


def parse_safety_json(text: str) -> SafetyResult:
  import re
  
  # Defensive parsing: some providers may return empty or non-JSON bodies.
  t = text.strip()
  if not t:
    raise ValueError("Safety agent returned empty response")
  
  # Remove markdown code blocks if present
  if '```' in t:
    t = re.sub(r'```json\s*', '', t)
    t = re.sub(r'```\s*', '', t)
  
  # Try to extract JSON from the response
  # Look for the first '{' and last '}' to extract just the JSON object
  first_brace = t.find('{')
  last_brace = t.rfind('}')
  
  if first_brace == -1 or last_brace == -1 or first_brace >= last_brace:
    raise ValueError(f"No valid JSON object found in safety response: {t!r}")
  
  json_str = t[first_brace:last_brace + 1].strip()
  
  if not json_str:
    raise ValueError("Extracted empty JSON string from safety response")
  
  try:
    obj: Any = json.loads(json_str)
  except json.JSONDecodeError as e:
    raise ValueError(f"Failed to parse safety JSON response: {e}; extracted={json_str!r}, original={t!r}")
  
  return SafetyResult.model_validate(obj)
