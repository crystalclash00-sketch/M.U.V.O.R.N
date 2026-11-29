from fastapi import FastAPI, HTTPException, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .config import get_settings

settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0")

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
    return {
        "status": "ok",
        "service": "api",
        "environment": settings.environment,
        "model_provider": settings.model_provider,
        "model_ready": False,
    }


@app.post("/v1/chat")
async def chat(payload: ChatRequest):
    # Never fake a response: a real inference adapter must be configured first.
    raise HTTPException(
        status_code=503,
        detail={
            "code": "model_not_configured",
            "message": "No language-model provider is configured on this server yet.",
        },
    )


@app.websocket("/v1/voice")
async def voice_gateway(websocket: WebSocket):
    await websocket.accept()
    await websocket.send_json({
        "type": "session.status",
        "status": "gateway_ready",
        "message": "Voice transport is online; speech/model adapters are not configured yet.",
    })
    await websocket.close(code=1000)
