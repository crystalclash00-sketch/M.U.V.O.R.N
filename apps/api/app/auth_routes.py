import hashlib
import secrets
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .config import get_settings
from .database import connect
from .security import hash_password, issue_token, require_user, verify_password

router = APIRouter(prefix="/v1/auth", tags=["authentication"])


class BootstrapRequest(BaseModel):
    setup_key: str = Field(min_length=16, max_length=256)
    username: str = Field(min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=12, max_length=256)
    device_name: str = Field(default="Owner device", max_length=80)


class LoginRequest(BaseModel):
    username: str = Field(min_length=3, max_length=40)
    password: str = Field(min_length=1, max_length=256)
    device_name: str = Field(default="New device", max_length=80)


class PairStartRequest(BaseModel):
    device_name: str = Field(min_length=1, max_length=80)


class PairClaimRequest(BaseModel):
    code: str = Field(min_length=8, max_length=8, pattern=r"^[0-9]{8}$")
    device_name: str = Field(min_length=1, max_length=80)


def _new_session(db, user_id: str, device_name: str) -> dict:
    device_id = str(uuid.uuid4())
    session_id = str(uuid.uuid4())
    db.execute("INSERT INTO devices(id,user_id,name) VALUES(?,?,?)", (device_id,user_id,device_name))
    db.execute("INSERT INTO sessions(id,user_id,device_id) VALUES(?,?,?)", (session_id,user_id,device_id))
    return {"access_token": issue_token(user_id, session_id), "token_type": "bearer", "device_id": device_id}


@router.post("/bootstrap")
async def bootstrap(payload: BootstrapRequest):
    settings = get_settings()
    if len(settings.bootstrap_key) < 16 or "replace" in settings.bootstrap_key.lower() or not secrets.compare_digest(payload.setup_key, settings.bootstrap_key):
        raise HTTPException(status_code=403, detail="Owner bootstrap is not enabled or setup key is invalid.")
    with connect() as db:
        if db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            raise HTTPException(status_code=409, detail="Owner account has already been created.")
        user_id = str(uuid.uuid4())
        db.execute("INSERT INTO users(id,username,password_hash) VALUES(?,?,?)",
                   (user_id,payload.username.lower(),hash_password(payload.password)))
        return _new_session(db,user_id,payload.device_name)


@router.post("/login")
async def login(payload: LoginRequest):
    with connect() as db:
        row = db.execute("SELECT id,password_hash FROM users WHERE username=?",
                         (payload.username.lower(),)).fetchone()
        if not row or not verify_password(payload.password,row["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid username or password.")
        return _new_session(db,row["id"],payload.device_name)


@router.get("/me")
async def me(user=Depends(require_user)):
    with connect() as db:
        row = db.execute("SELECT id,username,created_at FROM users WHERE id=?",(user["user_id"],)).fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="Account no longer exists.")
        return dict(row)


@router.post("/logout")
async def logout(user=Depends(require_user)):
    with connect() as db:
        db.execute("UPDATE sessions SET revoked_at=CURRENT_TIMESTAMP WHERE id=?",(user["session_id"],))
    return {"ok": True}


@router.get("/devices")
async def list_devices(user=Depends(require_user)):
    with connect() as db:
        rows = db.execute(
            "SELECT d.id,d.name,d.created_at,d.last_seen_at,COUNT(s.id) AS active_sessions "
            "FROM devices d LEFT JOIN sessions s ON s.device_id=d.id AND s.revoked_at IS NULL "
            "WHERE d.user_id=? GROUP BY d.id ORDER BY d.created_at DESC",
            (user["user_id"],)
        ).fetchall()
        return [dict(row) for row in rows]


@router.delete("/devices/{device_id}")
async def revoke_device(device_id: str, user=Depends(require_user)):
    with connect() as db:
        row = db.execute("SELECT id FROM devices WHERE id=? AND user_id=?",
                         (device_id,user["user_id"])).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Device not found.")
        db.execute(
            "UPDATE sessions SET revoked_at=CURRENT_TIMESTAMP WHERE device_id=? AND user_id=? AND revoked_at IS NULL",
            (device_id,user["user_id"])
        )
    return {"device_id": device_id, "revoked": True}


@router.post("/devices/pair/start")
async def pair_start(payload: PairStartRequest, user=Depends(require_user)):
    code = f"{secrets.randbelow(100_000_000):08d}"
    digest = hashlib.sha256(code.encode()).hexdigest()
    with connect() as db:
        db.execute("INSERT INTO pair_codes(code_hash,user_id,expires_at) VALUES(?,?,?)",
                   (digest,user["user_id"],int(time.time())+300))
    return {"pairing_code": code, "expires_in_seconds": 300, "code_digits": 8, "device_name_to_pair": payload.device_name}


@router.post("/devices/pair/claim")
async def pair_claim(payload: PairClaimRequest):
    digest = hashlib.sha256(payload.code.encode()).hexdigest()
    with connect() as db:
        row = db.execute("SELECT user_id,expires_at,consumed FROM pair_codes WHERE code_hash=?",(digest,)).fetchone()
        if not row or row["consumed"] or row["expires_at"] < int(time.time()):
            raise HTTPException(status_code=400, detail="Pairing code is invalid or expired.")
        db.execute("UPDATE pair_codes SET consumed=1 WHERE code_hash=?",(digest,))
        return _new_session(db,row["user_id"],payload.device_name)
