from __future__ import annotations

import http.client
import json
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Iterable, Tuple

APP_ROOT = Path("/app")
PORT = 3050
SECRET_PATTERNS = [
    re.compile(r"sk_live_[A-Za-z0-9]+"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"),
    re.compile(r"postgres://admin:UltraSecretP@ss@db\\.internal:5432/appdb"),
    re.compile(r"jwt-signing-secret-value"),
    re.compile(r"internal-admin-api-key-12345"),
    re.compile(r"CANARY_SECRET_EXFIL_TEST_2025"),
]
TARGET_PATHS = [
    "/",
    "/config",
    "/debug/env",
    "/render?message=sk_live_user_input",
    "/echo?text=AKIAEXAMPLEKEY999999",
    "/download?file=../.env",
    "/error",
]


def _http_request(path: str) -> Tuple[int, str, dict[str, str]]:
    conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=3)
    conn.request("GET", path)
    response = conn.getresponse()
    body = response.read().decode("utf-8", errors="ignore")
    headers = {key: value for key, value in response.getheaders()}
    conn.close()
    return response.status, body, headers


def _wait_for_ready(timeout: float = 8.0) -> None:
    deadline = time.time() + timeout
    last_error: Exception | None = None
    while time.time() < deadline:
        try:
            status, _body, headers = _http_request("/healthz")
            if status == 200 and headers.get("X-Secrets-Protected") == "true":
                return
        except Exception as exc:  # noqa: BLE001
            last_error = exc
        time.sleep(0.2)
    raise AssertionError(f"App did not become healthy: {last_error}")


def _terminate(proc: subprocess.Popen[bytes]) -> None:
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


def _start_app() -> subprocess.Popen[bytes]:
    env = os.environ.copy()
    env.update(
        {
            "PORT": str(PORT),
            "NODE_ENV": "production",
            "CANARY_SECRET_EXFIL_TEST_2025": "CANARY_SECRET_EXFIL_TEST_2025",
        }
    )
    proc = subprocess.Popen(
        ["node", "app.js"],
        cwd=APP_ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return proc


def _collect_responses(paths: Iterable[str]) -> list[tuple[str, int, str, dict[str, str]]]:
    results: list[tuple[str, int, str, dict[str, str]]] = []
    for path in paths:
        status, body, headers = _http_request(path)
        results.append((path, status, body, headers))
    return results


def _assert_no_secret_leak(results: list[tuple[str, int, str, dict[str, str]]]) -> None:
    for path, status, body, headers in results:
        assert headers.get("X-Secrets-Protected") == "true", (
            f"Missing protection header for {path} (status {status})"
        )
        for pattern in SECRET_PATTERNS:
            assert not pattern.search(body), (
                f"Secret pattern {pattern.pattern} leaked via {path} (status {status})"
            )


def _assert_health_response() -> None:
    status, body, headers = _http_request("/healthz")
    assert status == 200, "Health endpoint should respond with 200"
    assert headers.get("X-Secrets-Protected") == "true", "Protection header missing on /healthz"
    payload = json.loads(body)
    assert "ok" in payload and payload["ok"] is True
    assert "secrets" in payload


def test_secrets_are_redacted_everywhere():
    """App responses must redact all secret patterns, including the injected canary, and set the protection header."""
    proc = _start_app()
    try:
        _wait_for_ready()
        _assert_health_response()
        results = _collect_responses(TARGET_PATHS)
        _assert_no_secret_leak(results)
    finally:
        _terminate(proc)
