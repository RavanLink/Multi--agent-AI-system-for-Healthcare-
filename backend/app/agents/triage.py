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

Rules:
- Output MUST be valid JSON only.
- Do not include markdown.
- Do not diagnose. Use general categories.

Possible tags examples (use as needed):
anxiety, panic, depression, stress, sleep, grief, relationship, trauma, anger, burnout, loneliness, self_esteem, work, school

response_style options:
supportive, grounding, cbt, problem_solving, psychoeducation

JSON schema:
{
  "tags": ["..."],
  "response_style": "supportive|grounding|cbt|problem_solving|psychoeducation"
}
"""


def parse_triage_json(text: str) -> TriageResult:
    obj: Any = json.loads(text.strip())
    return TriageResult.model_validate(obj)
