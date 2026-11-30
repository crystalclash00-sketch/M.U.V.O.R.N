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
