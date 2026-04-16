"""Shared fixtures and helpers for Battleship milestone tests."""

import os
import subprocess
import time
from pathlib import Path

import httpx
import pytest

API_BASE = "http://127.0.0.1:5000"
SERVER_FILE = Path("/app/server")
CLI_FILE = Path("/app/game-cli.js")
TUI_FILE = Path("/app/game-tui.js")
ENGINE_JAR = Path("/app/target/battleship-1.0.0.jar")

SERVER_CMD = [str(SERVER_FILE)]


def run_jshell(script: str) -> subprocess.CompletedProcess:
    """Run a jshell batch with the packaged app on the class path (after mvn package)."""
    body = script.rstrip() + "\n/exit\n"
    return subprocess.run(
        ["jshell", "--class-path", str(ENGINE_JAR)],
        input=body,
        text=True,
        capture_output=True,
        timeout=120,
        cwd="/app",
    )


def _wait_for_server(base_url: str, timeout_sec: float = 15.0) -> bool:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
            r = httpx.get(f"{base_url}/health", timeout=1.0)
            if r.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(0.3)
    return False


@pytest.fixture(scope="module")
def server():
    """Start the Javalin HTTP server for all tests."""
    if not SERVER_FILE.exists():
        pytest.fail(f"Expected server file not found: {SERVER_FILE}")
    env = os.environ.copy()
    env["PORT"] = "5000"
    proc = subprocess.Popen(
        SERVER_CMD,
        cwd="/app",
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    if not _wait_for_server(API_BASE):
        stderr = proc.stderr.read() if proc.stderr else ""
        try:
            proc.terminate()
            proc.wait(timeout=3)
        except Exception:
            pass
        pytest.fail(f"Server did not become ready on {API_BASE}. stderr: {stderr}")
    yield proc
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def _register_player(base_url: str, name: str) -> str:
    response = httpx.post(f"{base_url}/register", json={"name": name}, timeout=4.0)
    assert response.status_code == 201, f"POST /register must return 201, got {response.status_code}: {response.text}"
    payload = response.json()
    assert "playerId" in payload
    assert payload.get("name") == name
    return payload["playerId"]


def _fleet_p1() -> list[dict]:
    return [
        {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
        {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
        {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
        {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
        {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
    ]


def _fleet_p2() -> list[dict]:
    return [
        {"row": 0, "col": 6, "length": 5, "orientation": "vertical"},
        {"row": 1, "col": 8, "length": 4, "orientation": "vertical"},
        {"row": 6, "col": 6, "length": 3, "orientation": "vertical"},
        {"row": 6, "col": 8, "length": 3, "orientation": "vertical"},
        {"row": 8, "col": 1, "length": 2, "orientation": "horizontal"},
    ]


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
        timeout=60,
    )


def _run_tui_demo(env: dict | None = None) -> subprocess.CompletedProcess:
    """Run game-tui.js --demo and return the result."""
    merged = os.environ.copy()
    if env:
        merged.update(env)
    return subprocess.run(
        ["node", str(TUI_FILE), "--demo"],
        cwd="/app",
        env=merged,
        text=True,
        capture_output=True,
        timeout=90,
    )
