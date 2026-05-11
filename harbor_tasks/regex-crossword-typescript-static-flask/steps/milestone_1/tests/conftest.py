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
UI_BASE = f"http://127.0.0.1:{PORT_UI}"
SERVER_JS = Path("/app/server.js")
CLUES_API = Path("/app/clues_api.py")
CLUES_API_SHA256 = "ed0a91f5062e5b952e067181ab6197689688043d4975e2a158a64f6117ed8fc7"
BOARD_OVERRIDE_PATH = Path("/tmp/regex_crossword_board_override.json")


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


def _wait_for_ui_server(max_attempts: int = 30, delay: float = 0.2) -> bool:
    """Wait until the Node UI server responds on the root URL."""
    import urllib.error
    import urllib.request

    for _ in range(max_attempts):
        try:
            with urllib.request.urlopen(f"{UI_BASE}/", timeout=1) as resp:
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
    env["REGEX_CROSSWORD_BOARD_OVERRIDE"] = str(BOARD_OVERRIDE_PATH)
    BOARD_OVERRIDE_PATH.unlink(missing_ok=True)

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

    BOARD_OVERRIDE_PATH.unlink(missing_ok=True)
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


@pytest.fixture(scope="session")
def start_node_server(start_clues_api):
    """Start the Node UI server for pytest checks that hit port 3000; reuse by Playwright."""
    _ = start_clues_api
    if not SERVER_JS.exists():
        pytest.fail(f"server.js not found at {SERVER_JS}")

    env = os.environ.copy()
    env["PORT"] = str(PORT_UI)
    env["API_BASE_URL"] = API_BASE

    proc = subprocess.Popen(
        ["node", str(SERVER_JS)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        cwd="/app",
        env=env,
    )

    if not _wait_for_ui_server():
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)
        stderr = proc.stderr.read() if proc.stderr else ""
        pytest.fail(f"Node server failed to start. stderr: {stderr}")

    yield proc

    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()

