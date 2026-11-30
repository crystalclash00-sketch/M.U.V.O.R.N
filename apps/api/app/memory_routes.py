import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from .database import connect
from .security import require_user

router = APIRouter(prefix="/v1", tags=["memory"])


class MemoryCreate(BaseModel):
    content: str = Field(min_length=1, max_length=12000)
    category: str = Field(default="note", min_length=1, max_length=40)


@router.get("/conversations")
async def conversations(user=Depends(require_user)):
    with connect() as db:
        rows = db.execute(
            "SELECT id,title,created_at,updated_at FROM conversations WHERE user_id=? ORDER BY updated_at DESC LIMIT 100",
            (user["user_id"],)
        ).fetchall()
        return [dict(row) for row in rows]


@router.get("/conversations/{conversation_id}/messages")
async def conversation_messages(conversation_id: str, user=Depends(require_user)):
    with connect() as db:
        owner = db.execute("SELECT 1 FROM conversations WHERE id=? AND user_id=?",
                           (conversation_id,user["user_id"])).fetchone()
        if not owner:
            raise HTTPException(status_code=404, detail="Conversation not found.")
        rows = db.execute("SELECT role,content,created_at FROM messages WHERE conversation_id=? ORDER BY id",
                          (conversation_id,)).fetchall()
        return [dict(row) for row in rows]


@router.get("/memories")
async def list_memories(q: str = Query(default="", max_length=300), user=Depends(require_user)):
    with connect() as db:
        if q.strip():
            rows = db.execute(
                "SELECT id,content,category,created_at FROM memories WHERE user_id=? AND content LIKE ? ORDER BY created_at DESC LIMIT 100",
                (user["user_id"],f"%{q.strip()}%")
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT id,content,category,created_at FROM memories WHERE user_id=? ORDER BY created_at DESC LIMIT 100",
                (user["user_id"],)
            ).fetchall()
        return [dict(row) for row in rows]


@router.post("/memories")
async def create_memory(payload: MemoryCreate, user=Depends(require_user)):
    memory_id = str(uuid.uuid4())
    with connect() as db:
        db.execute("INSERT INTO memories(id,user_id,content,category) VALUES(?,?,?,?)",
                   (memory_id,user["user_id"],payload.content,payload.category))
    return {"id": memory_id, "saved": True}


@router.delete("/memories/{memory_id}")
async def delete_memory(memory_id: str, user=Depends(require_user)):
    with connect() as db:
        result = db.execute("DELETE FROM memories WHERE id=? AND user_id=?",(memory_id,user["user_id"]))
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Memory not found.")
    return {"deleted": True}
