"""Milestone 1 — API authentication."""
import base64
import hashlib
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
                # Table may not exist yet if the agent lazily migrates on first request.
                pass
        conn.commit()


def test_health_returns_ok():
    """GET /health is public and returns 200 {"status":"ok"}."""
    r = requests.get(f"{API}/health", timeout=5)
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_register_creates_user_and_returns_201_with_user_object():
    """POST /auth/register returns 201 carrying the full user object shape."""
    r = requests.post(f"{API}/auth/register", json={"username": "alice", "password": "s3cret"}, timeout=5)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["username"] == "alice"
    assert body["role"] == "user"
    for key in ("id", "username", "role", "fullName", "createdAt", "updatedAt"):
        assert key in body, f"user object missing {key}"


def test_register_accepts_optional_fullName():
    """POST /auth/register with fullName stores and echoes it back."""
    r = requests.post(f"{API}/auth/register",
                      json={"username": "nameybob", "password": "pw", "fullName": "Name Y. Bob"}, timeout=5)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["fullName"] == "Name Y. Bob"


def test_plaintext_password_never_appears_in_any_file_under_app():
    """No file under /app/data or /app/logs may contain the plaintext password."""
    from pathlib import Path
    secret = "plaintext-marker-zxcvbnm"
    requests.post(f"{API}/auth/register", json={"username": "leakcheck", "password": secret}, timeout=5)
    requests.post(f"{API}/auth/login", json={"username": "leakcheck", "password": secret}, timeout=5)
    for root in ("/app/data", "/app/logs"):
        p = Path(root)
        if not p.exists():
            continue
        for f in p.rglob("*"):
            if f.is_file():
                try:
                    content = f.read_bytes()
                except Exception:
                    continue
                assert secret.encode() not in content, f"plaintext password leaked into {f}"


def test_register_rejects_duplicate_with_409():
    """POST /auth/register with an existing username returns 409."""
    requests.post(f"{API}/auth/register", json={"username": "bob", "password": "pw"}, timeout=5)
    r = requests.post(f"{API}/auth/register", json={"username": "bob", "password": "pw"}, timeout=5)
    assert r.status_code == 409


def test_register_rejects_missing_fields_with_400():
    """POST /auth/register without a password returns 400."""
    r = requests.post(f"{API}/auth/register", json={"username": "no-password"}, timeout=5)
    assert r.status_code == 400


def test_login_returns_random_hex_token_on_success():
    """Login returns a lowercase-hex token of at least 32 characters."""
    requests.post(f"{API}/auth/register", json={"username": "carol", "password": "pw"}, timeout=5)
    r = requests.post(f"{API}/auth/login", json={"username": "carol", "password": "pw"}, timeout=5)
    assert r.status_code == 200, r.text
    token = r.json()["token"]
    assert isinstance(token, str)
    assert len(token) >= 32, f"token too short: {len(token)}"
    assert all(c in "0123456789abcdef" for c in token), f"token must be lowercase hex: {token!r}"


def test_two_logins_return_distinct_tokens():
    """Successive logins for the same user yield different random tokens."""
    requests.post(f"{API}/auth/register", json={"username": "twotoken", "password": "pw"}, timeout=5)
    t1 = requests.post(f"{API}/auth/login", json={"username": "twotoken", "password": "pw"}, timeout=5).json()["token"]
    t2 = requests.post(f"{API}/auth/login", json={"username": "twotoken", "password": "pw"}, timeout=5).json()["token"]
    assert t1 != t2, "successive logins must produce different tokens"


def test_login_rejects_bad_password_with_401():
    """POST /auth/login with the wrong password returns 401."""
    requests.post(f"{API}/auth/register", json={"username": "dan", "password": "right"}, timeout=5)
    r = requests.post(f"{API}/auth/login", json={"username": "dan", "password": "wrong"}, timeout=5)
    assert r.status_code == 401


def test_login_rejects_unknown_user_with_401():
    """POST /auth/login for a non-existent user returns 401."""
    r = requests.post(f"{API}/auth/login", json={"username": "nobody", "password": "pw"}, timeout=5)
    assert r.status_code == 401


def test_passwords_are_stored_salted_and_hashed():
    """users.salt and users.password_hash exist and differ; plaintext is absent."""
    requests.post(f"{API}/auth/register", json={"username": "eve", "password": "plaintext-pw"}, timeout=5)
    with sqlite3.connect(DB) as conn:
        row = conn.execute("SELECT salt, password_hash FROM users WHERE username='eve'").fetchone()
    assert row, "user not inserted"
    salt, hash_ = row
    assert salt and hash_
    assert salt != hash_
    assert "plaintext-pw" != hash_ and "plaintext-pw" not in hash_


def test_password_hash_matches_PBKDF2_with_documented_parameters():
    """Stored hash must match PBKDF2WithHmacSHA256(password, salt, 120000, 32).

    Accepts both base64 and hex encoding for salt and hash, since the spec
    only mandates the KDF and its parameters, not the on-disk encoding.
    """
    requests.post(f"{API}/auth/register", json={"username": "kdfexact", "password": "known-password"}, timeout=5)
    with sqlite3.connect(DB) as conn:
        row = conn.execute("SELECT salt, password_hash FROM users WHERE username='kdfexact'").fetchone()
    assert row, "user not inserted"
    salt_raw, stored_hash = row

    def decode_candidates(s: str):
        out = []
        for dec in (base64.b64decode, bytes.fromhex):
            try:
                out.append(dec(s))
            except Exception:
                continue
        return out

    for salt in decode_candidates(salt_raw):
        expected = hashlib.pbkdf2_hmac("sha256", b"known-password", salt, 120_000, dklen=32)
        if stored_hash in (base64.b64encode(expected).decode(), expected.hex()):
            return
    raise AssertionError(
        "stored hash does not match PBKDF2WithHmacSHA256(password, salt, 120000, 32) "
        "under any base64/hex combination of the stored salt and hash. "
        f"Got salt={salt_raw!r}, hash={stored_hash!r}"
    )


def test_two_registrations_of_same_password_use_different_salts():
    """Same password across two users must produce distinct salts and hashes."""
    requests.post(f"{API}/auth/register", json={"username": "frank", "password": "same-pw"}, timeout=5)
    requests.post(f"{API}/auth/register", json={"username": "grace", "password": "same-pw"}, timeout=5)
    with sqlite3.connect(DB) as conn:
        rows = conn.execute("SELECT username, salt, password_hash FROM users WHERE username IN ('frank','grace')").fetchall()
    d = {r[0]: (r[1], r[2]) for r in rows}
    assert d["frank"][0] != d["grace"][0], "salts must differ"
    assert d["frank"][1] != d["grace"][1], "hashes must differ"


def test_admin_bootstrap_created_admin_user():
    """The admin seeded by `api-admin bootstrap-admin` has role='admin'."""
    with sqlite3.connect(DB) as conn:
        row = conn.execute("SELECT role FROM users WHERE username='admin'").fetchone()
    assert row and row[0] == "admin"
