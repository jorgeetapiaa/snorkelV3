"""Shared constants and fixtures for regex crossword TypeScript UI milestone tests."""

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

PORT_CLUES = 5000
PORT_UI = 3000
API_BASE = f"http://127.0.0.1:{PORT_CLUES}"
SERVER_JS = Path("/app/server.js")
CLUES_API = Path("/app/clues_api.py")
CLUES_API_SHA256 = "afb89c8d97b69e62b83e36ae1ba1d7dab5cc0be1416ced7dab42a3f710e755f2"

# Expected 6x7 solution (Hamlet: "Revenge his foul and most unnatural murder")
EXPECTED_ROWS = [
    "REVENGE",
    " HIS FO",  # space, HIS, space, FO
    "UL AND ",
    "MOST UN",
    "NATURAL",
    " MURDER",  # space, MURDER
]


def _wait_for_server(url: str = API_BASE, max_attempts: int = 30, delay: float = 0.2) -> bool:
    """Wait for a server to become ready."""
    import urllib.request
    import urllib.error

    for _ in range(max_attempts):
        try:
            with urllib.request.urlopen(f"{url}/health", timeout=1) as resp:
                if resp.status == 200:
                    return True
        except (urllib.error.URLError, OSError, TimeoutError):
            pass
        time.sleep(delay)
    return False


@pytest.fixture(scope="session", autouse=True)
def start_clues_api():
    """Start the clues API once for the full pytest session; stop it after all tests."""
    if not CLUES_API.exists():
        pytest.fail(f"Clues API not found: {CLUES_API}")

    env = os.environ.copy()
    env["PORT"] = str(PORT_CLUES)

    proc = subprocess.Popen(
        [sys.executable, str(CLUES_API)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        cwd="/app",
        env=env,
    )

    if not _wait_for_server():
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)
        stderr = proc.stderr.read() if proc.stderr else ""
        pytest.fail(f"Clues API failed to start. stderr: {stderr}")

    yield proc

    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()

