"""Shared fixtures for Mastermind milestone tests."""

import os
import subprocess
import time
from pathlib import Path

import pytest

API_BASE = "http://127.0.0.1:5000"
SERVER_FILE = Path("/app/server.py")
CLI_FILE = Path("/app/game-cli.js")
# System Python from the image (Flask installed there). uvx/pytest may set VIRTUAL_ENV/PYTHONPATH;
# avoid inheriting those so the server subprocess sees global site-packages.
SERVER_PYTHON = "/usr/local/bin/python3"


def _engine_path() -> Path:
    p1 = Path("/app/game_engine.py")
    p2 = Path("/app/src/game_engine.py")
    return p1 if p1.exists() else p2


def _wait_for_server(base_url: str, timeout_sec: float = 8.0) -> bool:
    import urllib.error
    import urllib.request

    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{base_url}/health", timeout=1.0) as resp:
                if resp.status == 200:
                    return True
        except (urllib.error.URLError, OSError, TimeoutError):
            pass
        time.sleep(0.2)
    return False


@pytest.fixture(scope="module")
def server():
    """Start the Flask server for all tests in the module."""
    if not SERVER_FILE.exists():
        pytest.fail(f"Expected server file not found: {SERVER_FILE}")
    env = os.environ.copy()
    env["PORT"] = "5000"
    for key in ("VIRTUAL_ENV", "PYTHONPATH"):
        env.pop(key, None)
    proc = subprocess.Popen(
        [SERVER_PYTHON, str(SERVER_FILE)],
        cwd="/app",
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    if not _wait_for_server(API_BASE):
        try:
            proc.terminate()
            proc.wait(timeout=3)
        except Exception:
            pass
        pytest.fail(f"Server did not become ready on {API_BASE}")
    yield proc
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def _run_cli(args: list[str], env: dict | None = None) -> subprocess.CompletedProcess:
    merged = os.environ.copy()
    if env:
        merged.update(env)
    return subprocess.run(
        ["node", str(CLI_FILE), *args],
        cwd="/app",
        env=merged,
        text=True,
        capture_output=True,
        timeout=120,
    )
