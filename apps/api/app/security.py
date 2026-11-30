import base64
import hashlib
import hmac
import json
import time
from typing import Any

from fastapi import Header, HTTPException

from .config import get_settings


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def hash_password(password: str) -> str:
    salt = __import__("secrets").token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return "pbkdf2_sha256$310000$" + _b64(salt) + "$" + _b64(digest)


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, rounds, salt, expected = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), _unb64(salt), int(rounds))
        return hmac.compare_digest(actual, _unb64(expected))
    except (ValueError, TypeError):
        return False


def issue_token(user_id: str, session_id: str) -> str:
    settings = get_settings()
    if len(settings.token_secret) < 32 or "replace" in settings.token_secret.lower():
        raise RuntimeError("MU_TOKEN_SECRET must be configured before authentication can be used.")
    payload = {"sub": user_id, "sid": session_id, "exp": int(time.time()) + settings.token_ttl_seconds}
    encoded = _b64(json.dumps(payload, separators=(",", ":")).encode())
    signature = hmac.new(settings.token_secret.encode(), encoded.encode(), hashlib.sha256).digest()
    return encoded + "." + _b64(signature)


def verify_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    try:
        encoded, signature = token.split(".", 1)
        expected = hmac.new(settings.token_secret.encode(), encoded.encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _unb64(signature)):
            raise ValueError("bad signature")
        payload = json.loads(_unb64(encoded))
        if int(payload["exp"]) < int(time.time()):
            raise ValueError("expired")
        return payload
    except Exception as exc:
        raise HTTPException(status_code=401, detail={"code": "invalid_session", "message": "Please sign in again."}) from exc


async def require_user(authorization: str | None = Header(default=None)) -> dict[str, str]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail={"code": "authentication_required", "message": "Sign in to continue."})
    payload = verify_token(authorization[7:].strip())
    from .database import connect
    with connect() as db:
        session = db.execute(
            "SELECT user_id FROM sessions WHERE id=? AND user_id=? AND revoked_at IS NULL",
            (str(payload["sid"]), str(payload["sub"]))
        ).fetchone()
    if not session:
        raise HTTPException(status_code=401, detail={"code": "session_revoked", "message": "This device session is no longer active."})
    return {"user_id": str(payload["sub"]), "session_id": str(payload["sid"])}
