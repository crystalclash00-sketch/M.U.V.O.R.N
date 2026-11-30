import json
import uuid

from fastapi import Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from httpx import HTTPError
from pydantic import BaseModel, Field

from .action_routes import router as action_router
from .auth_routes import router as auth_router
from .config import get_settings
from .database import connect, initialize_database
from .memory_routes import router as memory_router
from .providers.ollama import OllamaProvider
from .security import require_user, verify_token
from .skills import router as skills_router

settings = get_settings()
provider = OllamaProvider(settings)
app = FastAPI(title=settings.app_name, version="0.3.0")
app.include_router(auth_router)
app.include_router(action_router)
app.include_router(memory_router)
app.include_router(skills_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.on_event("startup")
async def startup():
    initialize_database()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    conversation_id: str | None = None


def _load_context(user_id: str, conversation_id: str | None, message: str) -> tuple[str, list[dict[str, str]]]:
    with connect() as db:
        if conversation_id:
            row = db.execute("SELECT id FROM conversations WHERE id=? AND user_id=?",
                             (conversation_id, user_id)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Conversation not found.")
            active_id = conversation_id
        else:
            active_id = str(uuid.uuid4())
            title = " ".join(message.split())[:72] or "New conversation"
            db.execute("INSERT INTO conversations(id,user_id,title) VALUES(?,?,?)",
                       (active_id,user_id,title))
        memory_rows = db.execute(
            "SELECT content FROM memories WHERE user_id=? ORDER BY created_at DESC LIMIT 12",
            (user_id,)
        ).fetchall()
        history_rows = db.execute(
            "SELECT role,content FROM messages WHERE conversation_id=? ORDER BY id DESC LIMIT 24",
            (active_id,)
        ).fetchall()
        keywords = [word.strip(".,!?;:\"'()[]{}").lower() for word in message.split()]
        keywords = [word for word in keywords if len(word) >= 4][:6]
        recalled_rows = []
        if keywords:
            conditions = " OR ".join(["content LIKE ?" for _ in keywords])
            recalled_rows = db.execute(
                "SELECT role,content FROM messages WHERE user_id=? AND conversation_id<>? AND (" + conditions + ") ORDER BY id DESC LIMIT 8",
                (user_id, active_id, *[f"%{word}%" for word in keywords])
            ).fetchall()
        db.execute("INSERT INTO messages(conversation_id,user_id,role,content) VALUES(?,?,?,?)",
                   (active_id,user_id,"user",message))
        db.execute("UPDATE conversations SET updated_at=CURRENT_TIMESTAMP WHERE id=?",(active_id,))
    memories = [row["content"] for row in memory_rows]
    recalled = [row["role"] + ": " + row["content"][:1200] for row in recalled_rows]
    system_prompt = (
        "You are M.U.V.O.R.N, a helpful, honest, privacy-conscious personal AI assistant. "
        "Do not claim to have executed actions unless a permitted tool confirms success. "
        "Ask before destructive, external, financial, or security-sensitive actions. "
        "Use saved notes and recalled history only when relevant.\\n"
        + ("Relevant saved memory:\\n- " + "\\n- ".join(memories) if memories else "")
        + ("\\nRelevant excerpts from older conversations:\\n- " + "\\n- ".join(recalled) if recalled else "")
    )
    history = [{"role": row["role"], "content": row["content"]} for row in reversed(history_rows)]
    return active_id, [{"role":"system","content":system_prompt}, *history, {"role":"user","content":message}]


def _save_assistant(user_id: str, conversation_id: str, reply: str) -> None:
    with connect() as db:
        db.execute("INSERT INTO messages(conversation_id,user_id,role,content) VALUES(?,?,?,?)",
                   (conversation_id,user_id,"assistant",reply))
        db.execute("UPDATE conversations SET updated_at=CURRENT_TIMESTAMP WHERE id=?",(conversation_id,))


@app.get("/v1/health")
async def health():
    model_ready = await provider.ready()
    with connect() as db:
        database_ready = db.execute("SELECT 1").fetchone()[0] == 1
    return {
        "status": "ok",
        "service": "api",
        "database_ready": database_ready,
        "model_provider": settings.model_provider,
        "model": settings.ollama_model,
        "model_ready": model_ready,
        "streaming_chat": True,
        "voice_transport": "websocket",
    }


@app.post("/v1/chat")
async def chat(payload: ChatRequest, user=Depends(require_user)):
    conversation_id, messages = _load_context(user["user_id"], payload.conversation_id, payload.message)
    try:
        reply = await provider.generate(messages)
        _save_assistant(user["user_id"], conversation_id, reply)
        return {"reply": reply, "conversation_id": conversation_id}
    except RuntimeError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "model_not_configured", "message": str(exc)},
        ) from exc
    except HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail={"code": "model_upstream_error", "message": "The configured inference service could not complete the request."},
        ) from exc


@app.websocket("/v1/voice")
async def voice_gateway(websocket: WebSocket):
    await websocket.accept()
    user_id = None
    try:
        auth_packet = await websocket.receive_json()
        token = auth_packet.get("token", "") if auth_packet.get("type") == "auth" else ""
        payload = verify_token(token)
        user_id = str(payload["sub"])
        with connect() as db:
            session = db.execute(
                "SELECT 1 FROM sessions WHERE id=? AND user_id=? AND revoked_at IS NULL",
                (str(payload["sid"]), user_id)
            ).fetchone()
        if not session:
            await websocket.send_json({"type":"error","code":"session_revoked","message":"Sign in again."})
            await websocket.close(code=4401)
            return
        await websocket.send_json({"type":"session.status","status":"authenticated","transport":"websocket"})
        while True:
            packet = await websocket.receive_json()
            if packet.get("type") != "user.transcript":
                await websocket.send_json({"type":"error","code":"unsupported_event","message":"Send user.transcript events."})
                continue
            text = str(packet.get("text", "")).strip()
            if not text or len(text) > 12000:
                await websocket.send_json({"type":"error","code":"invalid_transcript","message":"Transcript must contain 1–12000 characters."})
                continue
            try:
                conversation_id, messages = _load_context(user_id, packet.get("conversation_id"), text)
                await websocket.send_json({"type":"assistant.start","conversation_id":conversation_id})
                fragments = []
                async for fragment in provider.generate_stream(messages):
                    fragments.append(fragment)
                    await websocket.send_json({"type":"assistant.delta","text":fragment})
                answer = "".join(fragments).strip()
                if not answer:
                    raise RuntimeError("The model returned an empty response.")
                _save_assistant(user_id, conversation_id, answer)
                await websocket.send_json({"type":"assistant.done","conversation_id":conversation_id})
            except RuntimeError as exc:
                await websocket.send_json({"type":"error","code":"model_not_configured","message":str(exc)})
            except HTTPError:
                await websocket.send_json({"type":"error","code":"model_upstream_error","message":"The inference service failed."})
    except WebSocketDisconnect:
        return
    except Exception:
        try:
            await websocket.send_json({"type":"error","code":"voice_session_failed","message":"Voice session could not be authenticated or completed."})
            await websocket.close(code=4401)
        except Exception:
            return
