import os

import pytest

from app.config import get_settings
from app.database import connect, initialize_database
from app.security import hash_password, issue_token, verify_password, verify_token


@pytest.fixture(autouse=True)
def clear_settings_cache():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_password_hash_is_salted_and_verifiable():
    first = hash_password("a-strong-test-password")
    second = hash_password("a-strong-test-password")
    assert first != second
    assert verify_password("a-strong-test-password", first)
    assert not verify_password("wrong-password", first)


def test_signed_session_token_round_trip(monkeypatch):
    monkeypatch.setenv("MU_TOKEN_SECRET", "test-secret-" + "x" * 48)
    get_settings.cache_clear()
    token = issue_token("user-123", "session-456")
    payload = verify_token(token)
    assert payload["sub"] == "user-123"
    assert payload["sid"] == "session-456"


def test_database_initializes_persistent_tables(tmp_path, monkeypatch):
    monkeypatch.setenv("MU_DATABASE_PATH", str(tmp_path / "muvorn-test.sqlite3"))
    get_settings.cache_clear()
    initialize_database()
    with connect() as db:
        tables = {row["name"] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"users", "sessions", "devices", "conversations", "messages", "memories"} <= tables

def test_owner_auth_pairing_and_chat_archive(tmp_path, monkeypatch):
    monkeypatch.setenv("MU_DATABASE_PATH", str(tmp_path / "api-flow.sqlite3"))
    monkeypatch.setenv("MU_TOKEN_SECRET", "flow-test-secret-" + "z" * 48)
    monkeypatch.setenv("MU_BOOTSTRAP_KEY", "one-time-flow-setup-key-123")
    monkeypatch.setenv("MU_OLLAMA_BASE_URL", "")
    get_settings.cache_clear()

    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as client:
        created = client.post("/v1/auth/bootstrap", json={
            "setup_key": "one-time-flow-setup-key-123",
            "username": "owner_test",
            "password": "correct-horse-battery-staple",
            "device_name": "test desktop",
        })
        assert created.status_code == 200
        owner_token = created.json()["access_token"]
        headers = {"Authorization": "Bearer " + owner_token}

        assert client.get("/v1/auth/me", headers=headers).status_code == 200
        pair = client.post("/v1/auth/devices/pair/start", headers=headers,
                           json={"device_name": "test phone"})
        assert pair.status_code == 200
        claimed = client.post("/v1/auth/devices/pair/claim", json={
            "code": pair.json()["pairing_code"], "device_name": "test phone"
        })
        assert claimed.status_code == 200
        paired_headers = {"Authorization": "Bearer " + claimed.json()["access_token"]}
        assert client.get("/v1/auth/me", headers=paired_headers).status_code == 200

        devices = client.get("/v1/auth/devices", headers=headers)
        assert devices.status_code == 200 and len(devices.json()) == 2
        paired_device_id = claimed.json()["device_id"]
        revoked = client.delete("/v1/auth/devices/" + paired_device_id, headers=headers)
        assert revoked.status_code == 200
        assert client.get("/v1/auth/me", headers=paired_headers).status_code == 401

        requested = client.post("/v1/actions/request", headers=headers, json={
            "skill_id": "computer-control", "summary": "Open the selected project workspace"
        })
        assert requested.status_code == 200
        assert requested.json()["execution_enabled"] is False
        pending = client.get("/v1/actions/pending", headers=headers)
        assert pending.status_code == 200 and len(pending.json()) == 1
        decision = client.post(
            "/v1/actions/" + requested.json()["id"] + "/decision",
            headers=headers, json={"decision": "approve"}
        )
        assert decision.status_code == 200
        assert decision.json()["status"] == "approved"
        assert decision.json()["execution_enabled"] is False

        response = client.post("/v1/chat", headers=headers, json={"message": "remember this test transcript"})
        assert response.status_code == 503
        archived = client.get("/v1/conversations", headers=headers)
        assert archived.status_code == 200 and len(archived.json()) == 1
        conversation_id = archived.json()[0]["id"]
        transcript = client.get(f"/v1/conversations/{conversation_id}/messages", headers=headers)
        assert transcript.status_code == 200
        assert transcript.json()[0]["content"] == "remember this test transcript"

        saved_memory = client.post("/v1/memories", headers=headers, json={
            "content": "Owner prefers the assistant name M.U.V.O.R.N", "category": "preference"
        })
        assert saved_memory.status_code == 200
        memory_list = client.get("/v1/memories?q=assistant", headers=headers)
        assert memory_list.status_code == 200 and len(memory_list.json()) == 1

        assert client.post("/v1/auth/logout", headers=headers).status_code == 200
        assert client.get("/v1/auth/me", headers=headers).status_code == 401
