from fastapi import FastAPI, HTTPException, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from httpx import HTTPError
from pydantic import BaseModel, Field

from .config import get_settings
from .providers.ollama import OllamaProvider

settings = get_settings()
provider = OllamaProvider(settings)
app = FastAPI(title=settings.app_name, version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    conversation_id: str | None = None


@app.get("/v1/health")
async def health():
    model_ready = await provider.ready()
    return {
        "status": "ok",
        "service": "api",
        "environment": settings.environment,
        "model_provider": settings.model_provider,
        "model": settings.ollama_model,
        "model_ready": model_ready,
    }


@app.post("/v1/chat")
async def chat(payload: ChatRequest):
    try:
        reply = await provider.generate(payload.message)
        return {"reply": reply, "conversation_id": payload.conversation_id}
    except RuntimeError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "model_not_configured", "message": str(exc)},
        ) from exc
    except HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "code": "model_upstream_error",
                "message": "The configured inference service could not complete the request.",
            },
        ) from exc


@app.websocket("/v1/voice")
async def voice_gateway(websocket: WebSocket):
    await websocket.accept()
    await websocket.send_json({
        "type": "session.status",
        "status": "transport_ready",
        "message": "WebSocket transport is available; streaming speech adapters are not configured yet.",
    })
    await websocket.close(code=1000)
