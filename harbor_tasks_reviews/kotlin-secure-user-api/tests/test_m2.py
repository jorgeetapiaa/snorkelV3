"""Milestone 2 — API endpoints (user CRUD)."""
import os
import sqlite3
import pytest
import requests

PORT = os.environ.get("API_PORT", "8080")
API = f"http://127.0.0.1:{PORT}"
DB = "/app/data/api.db"


@pytest.fixture(autouse=True)
def clean_tables():
    """Reset tokens and non-admin users before each test, tolerating absent tables."""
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


def login_admin():
    """Helper: log in as the bootstrapped admin and return an auth header."""
    r = requests.post(f"{API}/auth/login", json={"username": "admin", "password": "admin-pw"}, timeout=5)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def register_and_login(username, password="pw"):
    """Helper: register a brand-new user and log them in immediately."""
    requests.post(f"{API}/auth/register", json={"username": username, "password": password}, timeout=5)
    r = requests.post(f"{API}/auth/login", json={"username": username, "password": password}, timeout=5)
    return {"Authorization": f"Bearer {r.json()['token']}"}, r.json()


def test_list_users_requires_auth():
    """GET /users without a bearer token returns 401."""
    r = requests.get(f"{API}/users", timeout=5)
    assert r.status_code == 401


def test_never_issued_bearer_token_returns_401():
    """A syntactically valid lowercase-hex token that was never issued must return 401."""
    # 64 lowercase hex chars — correct shape, never stored in the tokens table.
    bogus = "a" * 32 + "0" * 32
    r = requests.get(
        f"{API}/users",
        headers={"Authorization": f"Bearer {bogus}"},
        timeout=5,
    )
    assert r.status_code == 401, (
        f"never-issued bearer token must return 401, got {r.status_code} {r.text!r}"
    )


def test_list_users_forbids_non_admin():
    """GET /users by a regular user returns 403."""
    h, _ = register_and_login("noadmin")
    r = requests.get(f"{API}/users", headers=h, timeout=5)
    assert r.status_code == 403


def test_admin_can_list_users():
    """GET /users returns {"users":[...]} — a wrapped object, not a bare array."""
    h = login_admin()
    requests.post(f"{API}/auth/register", json={"username": "u1", "password": "pw"}, timeout=5)
    r = requests.get(f"{API}/users", headers=h, timeout=5)
    assert r.status_code == 200
    body = r.json()
    assert isinstance(body, dict), f"response must be wrapped under 'users', got {type(body).__name__}"
    assert "users" in body, f"missing 'users' key: {body}"
    assert isinstance(body["users"], list)
    usernames = {u["username"] for u in body["users"]}
    assert "admin" in usernames and "u1" in usernames


def test_non_admin_cannot_create_user():
    """POST /users by a non-admin must return 403."""
    h, _ = register_and_login("plain")
    r = requests.post(f"{API}/users", headers=h,
                      json={"username": "x", "password": "pw"}, timeout=5)
    assert r.status_code == 403


def test_get_unknown_user_returns_404():
    """GET /users/<unknown-id> must return 404."""
    h = login_admin()
    r = requests.get(f"{API}/users/99999", headers=h, timeout=5)
    assert r.status_code == 404


def test_expired_token_returns_401():
    """A token past its expires_at must be rejected with 401."""
    register_and_login("expires")
    # Force this user's most recent token to be expired directly in the DB
    from datetime import datetime, timedelta, timezone
    past = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    with sqlite3.connect(DB) as conn:
        row = conn.execute(
            "SELECT t.token FROM tokens t JOIN users u ON u.id = t.user_id "
            "WHERE u.username = 'expires' ORDER BY t.issued_at DESC LIMIT 1"
        ).fetchone()
        assert row, "no token issued for 'expires' user"
        token = row[0]
        conn.execute("UPDATE tokens SET expires_at = ? WHERE token = ?", (past, token))
        conn.commit()
    r = requests.get(f"{API}/users/1",
                     headers={"Authorization": f"Bearer {token}"}, timeout=5)
    assert r.status_code == 401, f"expected 401 for expired token, got {r.status_code}"


def test_admin_can_create_user_with_role():
    """POST /users returns 201 with the full user object."""
    h = login_admin()
    r = requests.post(f"{API}/users", headers=h,
                      json={"username": "ops", "password": "pw", "role": "admin", "fullName": "Ops"},
                      timeout=5)
    assert r.status_code == 201, r.text
    body = r.json()
    for key in ("id", "username", "role", "fullName", "createdAt", "updatedAt"):
        assert key in body, f"user object missing {key}: {body}"
    assert body["role"] == "admin"
    assert body["fullName"] == "Ops"


def test_create_user_rejects_invalid_role():
    """POST /users with a role not in {user, admin} returns 400."""
    h = login_admin()
    r = requests.post(f"{API}/users", headers=h, json={"username": "x", "password": "pw", "role": "root"}, timeout=5)
    assert r.status_code == 400


def test_get_user_by_id_allows_self_with_full_object():
    """GET /users/:id returns 200 with the full user object shape."""
    h, _ = register_and_login("selfish")
    r = requests.get(f"{API}/users/{_my_id('selfish')}", headers=h, timeout=5)
    assert r.status_code == 200
    body = r.json()
    for key in ("id", "username", "role", "fullName", "createdAt", "updatedAt"):
        assert key in body, f"user object missing {key}: {body}"
    assert body["username"] == "selfish"


def test_get_user_forbids_other_user():
    """GET /users/:id for another user's record by a non-admin returns 403."""
    h1, _ = register_and_login("alpha")
    register_and_login("beta")
    other_id = _my_id("beta")
    r = requests.get(f"{API}/users/{other_id}", headers=h1, timeout=5)
    assert r.status_code == 403


def test_admin_can_update_any_user_role_with_full_object():
    """PUT /users/:id returns 200 with the full user object shape."""
    h = login_admin()
    register_and_login("todemote")
    uid = _my_id("todemote")
    r = requests.put(f"{API}/users/{uid}", headers=h, json={"role": "admin"}, timeout=5)
    assert r.status_code == 200
    body = r.json()
    for key in ("id", "username", "role", "fullName", "createdAt", "updatedAt"):
        assert key in body, f"user object missing {key}: {body}"
    assert body["role"] == "admin"


def test_non_admin_cannot_escalate_role():
    """A non-admin PUT /users/:id attempting to change role returns 403."""
    h, _ = register_and_login("climber")
    uid = _my_id("climber")
    r = requests.put(f"{API}/users/{uid}", headers=h, json={"role": "admin"}, timeout=5)
    assert r.status_code == 403


def test_user_can_update_own_full_name():
    """A user can PUT their own /users/:id with fullName and get the updated object back."""
    h, _ = register_and_login("ray")
    uid = _my_id("ray")
    r = requests.put(f"{API}/users/{uid}", headers=h, json={"fullName": "Ray Donovan"}, timeout=5)
    assert r.status_code == 200
    assert r.json()["fullName"] == "Ray Donovan"


def test_admin_can_delete_user_returns_204_with_empty_body_and_404_on_reread():
    """DELETE /users/:id returns 204 with an empty body; subsequent GET is 404."""
    h = login_admin()
    register_and_login("doomed")
    uid = _my_id("doomed")
    r = requests.delete(f"{API}/users/{uid}", headers=h, timeout=5)
    assert r.status_code == 204
    assert r.content == b"", f"204 response must have an empty body, got {r.content!r}"
    r = requests.get(f"{API}/users/{uid}", headers=h, timeout=5)
    assert r.status_code == 404


def test_non_admin_cannot_delete():
    """DELETE /users/:id by a non-admin targeting another user returns 403."""
    h, _ = register_and_login("victim")
    register_and_login("bystander")
    vid = _my_id("victim")
    h2, _ = register_and_login("nope2")
    r = requests.delete(f"{API}/users/{vid}", headers=h2, timeout=5)
    assert r.status_code == 403


def _my_id(username):
    """Helper: fetch a user's primary-key id directly from the DB."""
    with sqlite3.connect(DB) as conn:
        row = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
    assert row, f"user {username} not in db"
    return row[0]
