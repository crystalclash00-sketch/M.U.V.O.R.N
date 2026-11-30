import time
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .database import connect
from .security import require_user

router = APIRouter(prefix="/v1/actions", tags=["permission broker"])

SKILL_RISKS = {
    "research": "low",
    "coding": "medium",
    "file-organizer": "medium",
    "computer-control": "high",
}


class ActionRequest(BaseModel):
    skill_id: str = Field(min_length=1, max_length=64)
    summary: str = Field(min_length=1, max_length=500)


class ActionDecision(BaseModel):
    decision: str = Field(pattern="^(approve|reject)$")


@router.get("/pending")
async def pending_actions(user=Depends(require_user)):
    with connect() as db:
        rows = db.execute(
            "SELECT id,skill_id,summary,risk,status,expires_at,created_at FROM tool_approvals WHERE user_id=? AND status='pending' ORDER BY created_at DESC",
            (user["user_id"],)
        ).fetchall()
        now = int(time.time())
        return [dict(row) for row in rows if row["expires_at"] >= now]


@router.post("/request")
async def request_action(payload: ActionRequest, user=Depends(require_user)):
    risk = SKILL_RISKS.get(payload.skill_id)
    if risk is None:
        raise HTTPException(status_code=404, detail="Unknown skill.")
    approval_id = str(uuid.uuid4())
    expires_at = int(time.time()) + 600
    with connect() as db:
        db.execute(
            "INSERT INTO tool_approvals(id,user_id,skill_id,summary,risk,status,expires_at) VALUES(?,?,?,?,?,'pending',?)",
            (approval_id,user["user_id"],payload.skill_id,payload.summary,risk,expires_at)
        )
    return {"id": approval_id, "status": "pending", "risk": risk, "expires_at": expires_at,
            "execution_enabled": False}


@router.post("/{approval_id}/decision")
async def decide_action(approval_id: str, payload: ActionDecision, user=Depends(require_user)):
    expired = False
    with connect() as db:
        row = db.execute(
            "SELECT status,expires_at FROM tool_approvals WHERE id=? AND user_id=?",
            (approval_id,user["user_id"])
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Permission request not found.")
        if row["status"] != "pending":
            raise HTTPException(status_code=409, detail="This permission request has already been decided.")
        if row["expires_at"] < int(time.time()):
            db.execute("UPDATE tool_approvals SET status='expired' WHERE id=?",(approval_id,))
            expired = True
        else:
            status = "approved" if payload.decision == "approve" else "rejected"
            db.execute("UPDATE tool_approvals SET status=? WHERE id=?",(status,approval_id))
    if expired:
        raise HTTPException(status_code=410, detail="Permission request expired.")
    return {"id": approval_id, "status": status, "execution_enabled": False,
            "message": "Approval is recorded only; no computer action is executed by this foundation."}
