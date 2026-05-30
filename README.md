# Multi--agent-AI-system-for-Healthcare-

## Backend (Python)

This repo now includes a Python-only backend under `backend/`.

### Configure

Set environment variables:

- `OPENAI_BASE_URL` (OpenAI-compatible base URL; can be `https://host` or `https://host/v1`)
- `OPENAI_API_KEY`
- `OPENAI_DEFAULT_MODEL` (optional; required if you don't pass `model` in requests)

### Run

```bash
python -m pip install -e backend
uvicorn backend.app.main:app --reload --port 8000
```

### Endpoints

- `GET /healthz`
- `GET /v1/models` (provider model list)
- `GET /models` (simplified model ids)
- `POST /v1/chat/completions` (OpenAI-compatible)
- `POST /chat` (app-friendly response including risk + triage)
