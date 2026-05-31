from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .model_registry import list_model_ids, list_models
from .orchestrator import run_multi_agent_chat
from .openai_client import create_openai_client
from .schemas import AppChatRequest, AppChatResponse, ModelFetchRequest, OpenAIChatCompletionsRequest

app = FastAPI(title="Mental Health Multi-Agent Backend", version="0.1.0")

# React dev server convenience; tighten in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.get("/healthz")
def healthz() -> dict:
    return {"ok": True}


@app.get("/")
def root() -> dict:
    return {
        "service": "mental-health-multi-agent-backend",
        "docs": "/docs",
        "endpoints": [
            "/healthz",
            "/v1/models",
            "/models",
            "/models/fetch",
            "/v1/chat/completions",
            "/chat",
        ],
    }


@app.get("/v1/models")
def v1_models() -> dict:
    try:
        models = list_models(force_refresh=False)
    except Exception as e:  # provider/network errors
        raise HTTPException(status_code=502, detail=f"Failed to list models: {e}")
    return {"object": "list", "data": models}


@app.get("/models")
def models_simple() -> list[str]:
    try:
        return list_model_ids(force_refresh=False)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to list models: {e}")


@app.post("/models/fetch")
def fetch_provider_models(req: ModelFetchRequest) -> list[str]:
    try:
        bundle = create_openai_client(base_url=req.base_url, api_key=req.api_key)
        resp = bundle.client.models.list()
        model_ids: list[str] = []
        for model in resp.data:
            model_id = getattr(model, "id", None)
            if isinstance(model_id, str) and model_id:
                model_ids.append(model_id)
        return sorted(set(model_ids))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to fetch provider models: {e}")


@app.post("/chat", response_model=AppChatResponse)
def chat(req: AppChatRequest) -> AppChatResponse:
    try:
        assistant, safety, triage, used_model, trace_id = run_multi_agent_chat(
            messages=[m.model_dump() for m in req.messages],
            model=req.model,
            base_url=req.base_url,
            api_key=req.api_key,
            temperature=req.temperature,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Upstream model error: {e}")

    return AppChatResponse(
        assistant_message=assistant,
        risk=safety.risk,  # type: ignore[arg-type]
        triage_tags=triage.tags,
        used_model=used_model,
        trace_id=trace_id,
    )


@app.post("/v1/chat/completions")
def v1_chat_completions(req: OpenAIChatCompletionsRequest) -> dict:
    # Minimal OpenAI-compatible surface; we only support plain text content.
    try:
        assistant, safety, triage, used_model, trace_id = run_multi_agent_chat(
            messages=req.messages,
            model=req.model,
            temperature=req.temperature,
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Upstream model error: {e}")

    # Return OpenAI-style response. (Not streaming.)
    return {
        "id": f"chatcmpl_{trace_id}",
        "object": "chat.completion",
        "model": used_model,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": assistant},
                "finish_reason": "stop",
            }
        ],
        "usage": None,
        # Extra metadata (non-standard) is safe to ignore by OpenAI clients.
        "_meta": {"risk": safety.risk, "triage_tags": triage.tags},
    }
