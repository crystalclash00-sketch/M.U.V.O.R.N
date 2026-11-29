# M.U.V.O.R.N API

FastAPI service foundation. The API is designed to be deployed to a reachable HTTPS host; production clients must use that host rather than localhost.

## Run locally for development

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Set `MU_BACKEND_CORS_ORIGINS` to a comma-separated allowlist before exposing the service publicly. Add authentication and TLS termination before production deployment.

The chat endpoint intentionally reports `model_not_configured` until a real inference adapter is configured. The health endpoint does not imply that an AI model is available.
