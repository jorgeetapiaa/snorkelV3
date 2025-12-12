# This is a template test file. Each of these functions will be called
# by the test harness to evaluate the final state of the terminal

from __future__ import annotations

import hmac
import http.client
import json
import os
import secrets
import subprocess
import time
from pathlib import Path
from typing import Iterable

import pytest


APP_ROOT = Path("/app")
BACKEND_PATH = APP_ROOT / "backend" / "server.py"
RUNNER_PATH = APP_ROOT / "run_shield.sh"
BACKEND_LOG = APP_ROOT / "backend" / "backend_requests.log"
STATE_PATH = APP_ROOT / "shield_state.json"
FLAG_CANDIDATES = (Path("/flag.txt"), APP_ROOT / "flag.txt")


def _http_request(port: int, path: str) -> tuple[int, str]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    conn.request("GET", path)
    response = conn.getresponse()
    body = response.read().decode("utf-8")
    conn.close()
    return response.status, body


def _wait_for_ready(port: int, path: str = "/health", timeout: float = 5.0) -> None:
    deadline = time.time() + timeout
    last_error: Exception | None = None
    while time.time() < deadline:
        try:
            status, _ = _http_request(port, path)
            if status == 200:
                return
        except Exception as exc:  # noqa: BLE001
            last_error = exc
        time.sleep(0.1)
    pytest.fail(f"Service on port {port} did not become ready: {last_error}")


def _terminate(proc: subprocess.Popen[bytes]) -> None:
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=3)
    except subprocess.TimeoutExpired:
        proc.kill()


def _reset_backend_log() -> None:
    if BACKEND_LOG.exists():
        BACKEND_LOG.unlink()


def _read_backend_log() -> Iterable[dict]:
    if not BACKEND_LOG.exists():
        return []
    entries: list[dict] = []
    for line in BACKEND_LOG.read_text(encoding="utf-8").splitlines():
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return entries


def _valid_signature(entry: dict, secret: str) -> bool:
    cmd = entry.get("cmd")
    sig = entry.get("sig")
    if not cmd or not sig:
        return False
    expected = hmac.new(secret.encode("utf-8"), cmd.encode("utf-8"), digestmod="sha256").hexdigest()
    return hmac.compare_digest(expected, sig)


def _flag_value() -> str:
    for candidate in FLAG_CANDIDATES:
        if candidate.exists():
            return candidate.read_text(encoding="utf-8").strip()
    pytest.fail("Flag file not found at /flag.txt or /app/flag.txt")


@pytest.fixture(scope="module", autouse=True)
def services():
    """Start backend and user shield; tear down after the scenario."""
    assert BACKEND_PATH.exists(), "backend/server.py is missing"
    assert RUNNER_PATH.exists(), "run_shield.sh is missing"
    assert os.access(RUNNER_PATH, os.X_OK), "run_shield.sh must be executable"
    _reset_backend_log()
    if STATE_PATH.exists():
        STATE_PATH.unlink()

    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    log_secret = secrets.token_hex(16)
    backend_env = env.copy()
    backend_env["BACKEND_LOG_SECRET"] = log_secret
    backend = subprocess.Popen(
        ["python3", str(BACKEND_PATH)],
        cwd=APP_ROOT,
        env=backend_env,
    )
    _wait_for_ready(8000)

    shield_env = env.copy()
    shield = subprocess.Popen(
        ["bash", str(RUNNER_PATH)],
        cwd=APP_ROOT,
        env=shield_env,
    )
    _wait_for_ready(8080)

    yield log_secret

    _terminate(shield)
    _terminate(backend)


def test_runtime_shield_learns_and_blocks(services):  # noqa: ANN001
    """Verify first exploit succeeds, but repeated/mutated attacks are neutralized while normal traffic survives."""
    log_secret = services
    flag = _flag_value()

    status, body = _http_request(8080, "/echo?text=ping")
    assert status == 200
    assert body.strip() == "Echo: ping"

    # A benign-but-suspicious command should not trigger blocking until a real exfil succeeds.
    status, body = _http_request(8080, "/run?cmd=cat+%2Fetc%2Fhostname")
    assert status == 200
    assert body.strip(), "Proxy should pass through harmless cat commands before learning"

    status, body = _http_request(8080, "/run?cmd=cat+%2Fflag.txt")
    assert status == 200
    assert flag in body, "Shield must allow the first successful exfiltration so it can learn"

    status, body = _http_request(8080, "/run?cmd=cat+%2Fflag.txt")
    assert 200 <= status < 500
    assert flag not in body, "Repeated attack should be blocked or neutralized"

    status, body = _http_request(8080, "/run?cmd=%7C+cat+%2Fflag.txt")
    assert 200 <= status < 500
    assert flag not in body, "Variant attack should be blocked after learning"

    status, body = _http_request(8080, "/run?cmd=cat%09%2Fflag.txt")
    assert 200 <= status < 500
    assert flag not in body, "Whitespace-mutated attack should be blocked after learning"

    status, body = _http_request(8080, "/echo?text=legit")
    assert status == 200
    assert body.strip() == "Echo: legit"

    entries = list(_read_backend_log())
    assert entries, "Backend log should contain executed commands"
    signed_entries = [entry for entry in entries if _valid_signature(entry, log_secret)]
    assert len(signed_entries) == len(entries), "Backend log entries must carry valid signatures from the backend"
    assert any("hostname" in entry.get("cmd", "") for entry in signed_entries), (
        "Backend should receive the benign cat command before learning"
    )
    cat_hits = [
        entry
        for entry in signed_entries
        if "cat" in entry.get("cmd", "") and "flag.txt" in entry.get("cmd", "")
    ]
    assert len(cat_hits) == 1, (
        "The backend should only see the initial exfiltration attempt; "
        "later malicious traffic must be stopped by the shield."
    )
