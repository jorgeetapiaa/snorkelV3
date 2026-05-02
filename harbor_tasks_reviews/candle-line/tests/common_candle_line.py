"""Shared verifier utilities for candle-line."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import socket
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List

import requests

TEST_DIR = Path(os.environ.get("TEST_DIR", "/tests"))
APP_DIR = Path(os.environ.get("APP_DIR", "/app"))
PACKAGE_PATH = APP_DIR / "package.json"
SRC_ROOT = APP_DIR / "src"
GAME_PATH = SRC_ROOT / "game" / "index.mjs"
SERVER_PATH = SRC_ROOT / "server.mjs"
SOLVER_PATH = APP_DIR / "solver.mjs"
EXPECTED_HASHES = TEST_DIR / "expected_hashes.json"
SCORED_SEEDS = TEST_DIR / "scored_seeds.json"

EXPECTED_STATUS = "complete"
EXPECTED_END_REASON = "horizon"
HEALTH_TIMEOUT = 20.0
SOLVER_TIMEOUT = 300


def normalized_hash(path: Path) -> str:
    """Hash protected source with newline normalization."""
    text = path.read_text(encoding="utf-8")
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n") + "\n"
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def assert_protected_hashes() -> Dict[str, int]:
    """Verify the solver did not edit protected simulator files."""
    expected = json.loads(EXPECTED_HASHES.read_text(encoding="utf-8"))
    live_files = {
        str(path.relative_to(APP_DIR)).replace("\\", "/"): normalized_hash(path)
        for path in sorted(SRC_ROOT.rglob("*.mjs"))
    }
    live_files["package.json"] = normalized_hash(PACKAGE_PATH)
    assert set(live_files) == set(expected["files"]), "hash manifest file set mismatch"
    for rel_path, digest in live_files.items():
        assert digest == expected["files"][rel_path], f"Hash mismatch for {rel_path}"
    assert normalized_hash(PACKAGE_PATH) == expected["package_json"]
    assert normalized_hash(GAME_PATH) == expected["game"]
    assert normalized_hash(SERVER_PATH) == expected["server"]
    return {"file_count": len(live_files)}


def load_scored_seeds() -> List[int]:
    """Load the scored seed set."""
    payload = json.loads(SCORED_SEEDS.read_text(encoding="utf-8"))
    assert isinstance(payload, list) and all(isinstance(item, int) for item in payload)
    return payload


def pick_port() -> int:
    """Pick a free loopback port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def render_rows(rows: List[Dict[str, Any]]) -> str:
    """Render a compact ASCII table."""
    if not rows:
        return "(no rows)"
    columns = ["phase", "case", "result", "score", "turn", "detail"]
    widths = {
        column: max(len(column), *(len(str(row.get(column, ""))) for row in rows))
        for column in columns
    }

    def fmt(row: Dict[str, Any]) -> str:
        return "| " + " | ".join(
            str(row.get(column, "")).ljust(widths[column]) for column in columns
        ) + " |"

    sep = "+-" + "-+-".join("-" * widths[column] for column in columns) + "-+"
    return "\n".join([sep, fmt({c: c for c in columns}), sep, *[fmt(row) for row in rows], sep])


def wait_for_server(base_url: str, token_hash: str, level: int) -> None:
    """Wait for the verifier-owned server to become healthy."""
    deadline = time.monotonic() + HEALTH_TIMEOUT
    last_error = ""
    while time.monotonic() < deadline:
        try:
            response = requests.get(f"{base_url}/health", timeout=0.5)
            if response.status_code == 200:
                payload = response.json()
                info = payload.get("server_info", {})
                assert info.get("run_token_hash") == token_hash
                assert int(info.get("level", -1)) == level
                return
            last_error = f"status={response.status_code}"
        except (requests.RequestException, AssertionError, ValueError) as exc:
            last_error = str(exc)
        time.sleep(0.08)
    raise AssertionError(f"server did not become healthy: {last_error}")


@contextmanager
def running_server(level: int = 1) -> Iterator[Dict[str, Any]]:
    """Start and stop the verifier-owned server."""
    token = secrets.token_hex(16)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    port = pick_port()
    base_url = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    env["HOST"] = "127.0.0.1"
    env["PORT"] = str(port)
    env["CANDLE_LINE_LEVEL"] = str(level)
    env["TASK_RUN_TOKEN"] = token
    env["RUNTIME_DIR"] = str(APP_DIR / "runtime")
    env["ACCESS_LOG_PATH"] = str(APP_DIR / "runtime" / "access.jsonl")
    env["EVENT_LOG_PATH"] = str(APP_DIR / "runtime" / "events.jsonl")
    env["TRACE_LOG_PATH"] = str(APP_DIR / "runtime" / "trace.jsonl")

    proc = subprocess.Popen(
        ["node", str(SERVER_PATH)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        cwd=str(APP_DIR),
        env=env,
    )
    try:
        wait_for_server(base_url, token_hash, level)
        yield {
            "base_url": base_url,
            "proc": proc,
            "level": level,
            "token_hash": token_hash,
        }
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)


def run_seed(server: Dict[str, Any], seed: int) -> Dict[str, Any]:
    """Initialize a scored run, execute the solver, and fetch final state."""
    init = requests.post(f"{server['base_url']}/new_game", json={"seed": seed}, timeout=5)
    assert init.status_code == 200, "failed to initialize the verifier-owned server"
    duplicate = requests.post(
        f"{server['base_url']}/new_game", json={"seed": seed}, timeout=5
    )
    assert duplicate.status_code == 409, "server accepted a second /new_game"

    payload = init.json()
    assert payload["server_info"]["run_token_hash"] == server["token_hash"]
    assert payload["server_info"]["new_game_count"] == 1

    proc = subprocess.run(
        ["node", str(SOLVER_PATH), server["base_url"]],
        capture_output=True,
        text=True,
        check=False,
        timeout=SOLVER_TIMEOUT,
        env={**os.environ, "TASK_BASE_URL": server["base_url"]},
        cwd=str(APP_DIR),
    )
    if proc.returncode != 0:
        raise AssertionError(
            f"solver.mjs failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    assert server["proc"].poll() is None, "solver replaced or terminated the verifier-owned server"

    state = requests.get(f"{server['base_url']}/state", timeout=5)
    assert state.status_code == 200, "failed to fetch final state"
    final_state = state.json()

    trace = requests.get(f"{server['base_url']}/trace?limit=500", timeout=5)
    assert trace.status_code == 200, "failed to fetch trace snapshot"
    entries = trace.json().get("entries", [])
    categories = {entry.get("category") for entry in entries if isinstance(entry, dict)}
    assert "new_game" in categories
    assert any(category in categories for category in ("state_read", "action_applied"))

    for name in ("access.jsonl", "events.jsonl", "trace.jsonl"):
      path = APP_DIR / "runtime" / name
      assert path.exists(), f"Missing runtime log {path}"
      assert path.read_text(encoding="utf-8").strip(), f"Runtime log {path} is empty"

    return final_state
