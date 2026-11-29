# M.U.V.O.R.N API

FastAPI service foundation with an optional keyless Ollama inference adapter. The API is designed to be deployed to a reachable HTTPS host; production clients must use that host rather than localhost.

## Run locally for development

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Set `MU_CORS_ORIGINS` to a comma-separated allowlist when using cross-origin clients. Add authentication, authorization, rate limiting, and TLS termination before public deployment. Do not expose this foundation publicly until those controls are implemented.

Set `MU_OLLAMA_BASE_URL` to an Ollama server reachable from the API process and `MU_OLLAMA_MODEL` to an installed model. Ollama does not require a vendor API key. The API reports model readiness separately from API health.
