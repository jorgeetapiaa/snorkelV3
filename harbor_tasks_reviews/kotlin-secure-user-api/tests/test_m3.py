"""Milestone 3 — Performance monitoring and logging."""
import json
import os
import sqlite3
from pathlib import Path
import pytest
import requests

PORT = os.environ.get("API_PORT", "8080")
API = f"http://127.0.0.1:{PORT}"
DB = "/app/data/api.db"
LOG = Path("/app/logs/api.log")


@pytest.fixture(autouse=True)
def clean_tables():
    """Reset tokens, non-admin users, and the request log before each test (table-absent tolerant)."""
    with sqlite3.connect(DB) as conn:
        for stmt in (
            "DELETE FROM tokens",
            "DELETE FROM users WHERE username NOT IN ('admin')",
        ):
            try:
                conn.execute(stmt)
            except sqlite3.OperationalError:
                pass
        conn.commit()
    if LOG.exists():
        LOG.unlink()


def login_admin():
    """Helper: log in as the bootstrapped admin and return an auth header."""
    r = requests.post(f"{API}/auth/login", json={"username": "admin", "password": "admin-pw"}, timeout=5)
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_request_log_is_jsonl_with_required_fields_and_ISO8601_timestamp():
    """JSONL entries include all six required fields; timestamp parses as ISO-8601 UTC."""
    from datetime import datetime
    requests.get(f"{API}/health", timeout=5)
    assert LOG.exists()
    lines = [ln for ln in LOG.read_text().splitlines() if ln.strip()]
    assert lines
    entry = json.loads(lines[-1])
    for key in ("timestamp", "method", "path", "status", "durationMs", "userId"):
        assert key in entry, f"missing {key}"
    assert entry["method"] == "GET"
    assert entry["path"] == "/health"
    assert entry["status"] == 200
    assert isinstance(entry["durationMs"], int) and not isinstance(entry["durationMs"], bool), \
        f"durationMs must be an integer, got {type(entry['durationMs']).__name__}: {entry['durationMs']!r}"
    ts = entry["timestamp"]
    parsed = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    assert parsed.tzinfo is not None, f"timestamp must be UTC/offset-aware, got {ts!r}"


def test_unauthenticated_request_logs_userId_as_null():
    """A request without a bearer token must log userId: null."""
    requests.get(f"{API}/health", timeout=5)
    lines = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.strip()]
    unauthed = [e for e in lines if e["path"] == "/health" and e["method"] == "GET"]
    assert unauthed, "no /health entry found"
    assert unauthed[-1]["userId"] is None, f"expected userId null for unauthenticated request, got {unauthed[-1]['userId']}"


def test_authenticated_request_logs_userId_as_integer():
    """An authenticated request must log userId as the caller's user id (an integer)."""
    h = login_admin()
    requests.get(f"{API}/users", headers=h, timeout=5)
    lines = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.strip()]
    users_entries = [e for e in lines if e["path"] == "/users" and e["method"] == "GET"]
    assert users_entries
    assert isinstance(users_entries[-1]["userId"], int), \
        f"expected integer userId, got {users_entries[-1]['userId']!r}"


def test_failed_auth_is_logged_with_401_status():
    """An unauthenticated /users GET must log with status 401."""
    requests.get(f"{API}/users", timeout=5)  # no token
    lines = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.strip()]
    matches = [e for e in lines if e["path"] == "/users" and e["method"] == "GET"]
    assert matches, "expected /users entry"
    assert matches[-1]["status"] == 401


def test_metrics_requires_admin():
    """GET /metrics is 401 without a token and 403 for a non-admin."""
    r = requests.get(f"{API}/metrics", timeout=5)
    assert r.status_code == 401
    requests.post(f"{API}/auth/register", json={"username": "joe", "password": "pw"}, timeout=5)
    r = requests.post(f"{API}/auth/login", json={"username": "joe", "password": "pw"}, timeout=5)
    token = r.json()["token"]
    r = requests.get(f"{API}/metrics", headers={"Authorization": f"Bearer {token}"}, timeout=5)
    assert r.status_code == 403


def test_metrics_snapshot_includes_core_aggregates():
    """GET /metrics returns totalRequests, avgDurationMs, requestsByStatus, and requestsByPath."""
    h = login_admin()
    requests.get(f"{API}/health", timeout=5)
    requests.get(f"{API}/health", timeout=5)
    requests.get(f"{API}/users", headers=h, timeout=5)
    r = requests.get(f"{API}/metrics", headers=h, timeout=5)
    assert r.status_code == 200, r.text
    body = r.json()
    for key in ("totalRequests", "avgDurationMs", "requestsByStatus", "requestsByPath"):
        assert key in body
    assert body["totalRequests"] >= 3
    assert body["requestsByStatus"].get("200", 0) >= 2
    assert body["requestsByPath"].get("/health", 0) >= 2


def test_metrics_accepts_either_raw_or_normalized_id_path():
    """/users/:id traffic appears in requestsByPath as either '/users/:id' or the raw numeric path."""
    h = login_admin()
    r = requests.get(f"{API}/users/1", headers=h, timeout=5)
    assert r.status_code in (200, 404)
    r = requests.get(f"{API}/metrics", headers=h, timeout=5)
    body = r.json()
    paths = body["requestsByPath"]
    assert "/users/:id" in paths or "/users/1" in paths
