"""Shared helpers and fixtures for Minesweeper TypeScript milestone tests."""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path
from typing import Any

import httpx
import pytest

API_BASE = "http://127.0.0.1:5000"
UI_BASE = "http://127.0.0.1:3000"
SERVER_JS = Path("/app/server.js")
DEMO_JS = Path("/app/demo.js")
UI_APP = Path("/app/ui/src/App.tsx")
UI_DIST_INDEX = Path("/app/ui/dist/index.html")


def _wait_for_http(url: str, timeout_sec: float = 15.0) -> bool:
    """Poll url until any HTTP response below 500 arrives or the deadline lapses."""
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
            r = httpx.get(url, timeout=1.5)
            if r.status_code < 500:
                return True
        except Exception:
            pass
        time.sleep(0.2)
    return False


@pytest.fixture(scope="module")
def server():
    """Start the HTTP server with PORT unset so the default listen port (5000) path runs."""
    if not SERVER_JS.exists():
        pytest.fail(f"Expected Node server entrypoint not found: {SERVER_JS}")
    env = os.environ.copy()
    env.pop("PORT", None)
    proc = subprocess.Popen(
        ["node", str(SERVER_JS)],
        cwd="/app",
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    if not _wait_for_http(f"{API_BASE}/health"):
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


@pytest.fixture(scope="module")
def ui_server():
    """Serve built React UI at port 3000 for browser checks."""
    if not UI_DIST_INDEX.exists():
        pytest.fail(f"Expected built React UI file missing: {UI_DIST_INDEX}")
    proc = subprocess.Popen(
        ["python3", "-m", "http.server", "3000", "--directory", "/app/ui/dist"],
        cwd="/app",
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    if not _wait_for_http(UI_BASE):
        stderr = proc.stderr.read() if proc.stderr else ""
        try:
            proc.terminate()
            proc.wait(timeout=3)
        except Exception:
            pass
        pytest.fail(f"UI did not become ready on {UI_BASE}. stderr: {stderr}")
    yield proc
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def _create_game(base_url: str = API_BASE, seed: int | None = None) -> str:
    """Create a game and return the gameId; pass seed for deterministic mine placement."""
    payload: dict[str, int] = {}
    if seed is not None:
        payload["seed"] = int(seed)
    r = httpx.post(f"{base_url}/games", json=payload, timeout=4.0)
    assert r.status_code == 201, f"POST /games must return 201, got {r.status_code}: {r.text}"
    data = r.json()
    assert "gameId" in data
    return data["gameId"]


def result_row(phase: str, case: str, result: str, detail: str) -> dict[str, Any]:
    """Build one milestone ledger row."""
    return {"phase": phase, "case": case, "result": result, "detail": detail}


def ledger_text(rows: list[dict[str, Any]]) -> str:
    """Render milestone rows as aligned text."""
    if not rows:
        return "(no rows)"
    headings = ("phase", "case", "result", "detail")
    cells = [{h: str(row.get(h, "")) for h in headings} for row in rows]
    widths = {h: max(len(h), *(len(row[h]) for row in cells)) for h in headings}

    def render(row: dict[str, str]) -> str:
        return "  ".join(row[h].ljust(widths[h]) for h in headings)

    return "\n".join(
        [
            render({h: h for h in headings}),
            render({h: "-" * widths[h] for h in headings}),
            *(render(row) for row in cells),
        ]
    )
