from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, Field


class TriageResult(BaseModel):
    tags: list[str] = Field(default_factory=list, description="Topic/style tags")
    response_style: str = Field(
        default="supportive",
        description="supportive|grounding|cbt|problem_solving|psychoeducation",
    )


TRIAGE_SYSTEM_PROMPT = """You are TriageAgent for a mental health support assistant.

Task: Classify the user's intent and choose a response_style.

CRITICAL RULES:
- Your ENTIRE response must be ONLY valid JSON with NO additional text
- Do NOT include any explanations, reasoning, or commentary
- Do NOT include markdown code blocks or backticks
- Do NOT write any text before or after the JSON
- Do not diagnose. Use general categories.

Possible tags examples (use as needed):
anxiety, panic, depression, stress, sleep, grief, relationship, trauma, anger, burnout, loneliness, self_esteem, work, school

response_style options:
supportive, grounding, cbt, problem_solving, psychoeducation

OUTPUT FORMAT (and nothing else):
{
  "tags": ["..."],
  "response_style": "supportive"
}
"""


def parse_triage_json(text: str) -> TriageResult:
    import re
    
    t = text.strip()
    if not t:
        raise ValueError("Triage agent returned empty response")
    
    # Remove markdown code blocks first if present
    if '```' in t:
        # Remove all markdown code block markers
        t = re.sub(r'```json\s*', '', t)
        t = re.sub(r'```\s*', '', t)
    
    # Try to extract JSON from the response
    # Look for the first '{' and last '}' to extract just the JSON object
    first_brace = t.find('{')
    last_brace = t.rfind('}')
    
    if first_brace == -1 or last_brace == -1 or first_brace >= last_brace:
        raise ValueError(f"No valid JSON object found in triage response: {t!r}")
    
    json_str = t[first_brace:last_brace + 1].strip()
    
    if not json_str:
        raise ValueError("Extracted empty JSON string from triage response")
    
    try:
        obj: Any = json.loads(json_str)
    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse triage JSON response: {e}; extracted={json_str!r}, original={t!r}")
    
    return TriageResult.model_validate(obj)
