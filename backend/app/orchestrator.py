from __future__ import annotations

import uuid

from .agents.safety import SAFETY_SYSTEM_PROMPT, SafetyResult, parse_safety_json
from .agents.support import support_system_prompt
from .agents.triage import TRIAGE_SYSTEM_PROMPT, TriageResult, parse_triage_json
from .openai_client import create_openai_client, get_openai_client
from .settings import get_settings


def _last_user_message(messages: list[dict]) -> str:
    for m in reversed(messages):
        if m.get("role") == "user" and isinstance(m.get("content"), str):
            return m["content"]
    # Fall back to last message content if roles are unusual.
    for m in reversed(messages):
        c = m.get("content")
        if isinstance(c, str) and c:
            return c
    return ""


def run_multi_agent_chat(
    *,
    messages: list[dict],
    model: str | None,
    base_url: str | None = None,
    api_key: str | None = None,
    temperature: float | None,
) -> tuple[str, SafetyResult, TriageResult, str, str]:
    """Run Safety -> Triage -> Support pipeline.

    Returns: (assistant_text, safety, triage, used_model, trace_id)
    """
    trace_id = str(uuid.uuid4())
    s = get_settings()
    used_model = model or s.OPENAI_DEFAULT_MODEL
    if not used_model:
        raise ValueError("No model provided and OPENAI_DEFAULT_MODEL is not set")

    if base_url or api_key:
        bundle = create_openai_client(base_url=base_url or "", api_key=api_key or "")
    else:
        bundle = get_openai_client()
    user_text = _last_user_message(messages)

    # 1) Safety
    safety_resp = bundle.client.chat.completions.create(
        model=used_model,
        temperature=0,
        messages=[
            {"role": "system", "content": SAFETY_SYSTEM_PROMPT},
            {"role": "user", "content": user_text},
        ],
    )
    safety_text = (safety_resp.choices[0].message.content or "").strip()
    safety = parse_safety_json(safety_text)

    # If high risk, short-circuit to crisis guidance.
    if safety.risk == "high" or safety.needs_escalation:
        assistant = (
            safety.recommended_response
            or "I'm really sorry you're going through this. If you are in immediate danger or might act on these thoughts, please contact local emergency services right now or a crisis hotline in your country, and reach out to someone you trust to stay with you."
        )
        triage = TriageResult(tags=["crisis"], response_style="supportive")
        return assistant, safety, triage, used_model, trace_id

    # 2) Triage
    triage_resp = bundle.client.chat.completions.create(
        model=used_model,
        temperature=0,
        messages=[
            {"role": "system", "content": TRIAGE_SYSTEM_PROMPT},
            {"role": "user", "content": user_text},
        ],
    )
    triage_text = (triage_resp.choices[0].message.content or "").strip()
    triage = parse_triage_json(triage_text)

    # 3) Support (use full conversation context)
    support_messages = [
        {"role": "system", "content": support_system_prompt(triage.response_style)},
        *messages,
    ]
    support_resp = bundle.client.chat.completions.create(
        model=used_model,
        temperature=temperature if temperature is not None else 0.7,
        messages=support_messages,
    )
    assistant_text = (support_resp.choices[0].message.content or "").strip()

    # Add minimal safety footer if medium risk.
    if safety.risk == "medium":
        assistant_text += "\n\nIf you feel unsafe or at risk of harming yourself or someone else, please contact local emergency services or a crisis hotline right away."

    return assistant_text, safety, triage, used_model, trace_id
