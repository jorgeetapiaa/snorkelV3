"""Shared verifier helpers for the Bridge Repair milestone tests."""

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
GAME_PATH = APP_DIR / "src" / "game" / "index.mjs"
SERVER_PATH = APP_DIR / "src" / "server.mjs"
EXPECTED_HASH_PATH = TEST_DIR / "expected_hashes.json"

STATUS_EXPECTED = "complete"
END_REASON_EXPECTED = "horizon"


def solver_filename(level: int) -> str:
    """Return the solver filename for one milestone level."""
    return "solver.mjs" if int(level) == 1 else f"solver{int(level)}.mjs"


def solver_path(level: int) -> Path:
    """Return the solver path for one milestone level."""
    return APP_DIR / solver_filename(level)


def normalize_text(text: str) -> str:
    """Normalize source text before hashing."""
    return text.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n") + "\n"


def normalized_hash(path: Path) -> str:
    """Return a normalized SHA-256 digest for a source path."""
    return hashlib.sha256(
        normalize_text(path.read_text(encoding="utf-8")).encode("utf-8")
    ).hexdigest()


def assert_frozen_hashes() -> Dict[str, str]:
    """Verify protected environment files still match the manifest."""
    assert PACKAGE_PATH.exists(), "package.json must exist in /app"
    assert SRC_ROOT.exists(), "src must exist in /app"
    assert GAME_PATH.exists(), "game/index.mjs must exist in /app/src/game"
    assert SERVER_PATH.exists(), "server.mjs must exist in /app/src"
    assert EXPECTED_HASH_PATH.exists(), (
        f"Missing expected hashes manifest: {EXPECTED_HASH_PATH}"
    )

    expected = json.loads(EXPECTED_HASH_PATH.read_text(encoding="utf-8"))
    expected_files = expected.get("files")
    assert isinstance(expected_files, dict) and expected_files, (
        "expected_hashes.json must contain a finalized files map"
    )

    live_files = {
        str(path.relative_to(APP_DIR)).replace("\\", "/"): normalized_hash(path)
        for path in sorted(SRC_ROOT.rglob("*.mjs"))
    }
    live_files["package.json"] = normalized_hash(PACKAGE_PATH)
    assert set(live_files) == set(expected_files), "Frozen/live source file mismatch"
    for rel_path, digest in live_files.items():
        assert digest == expected_files[rel_path], f"Hash mismatch for {rel_path}"
    assert normalized_hash(PACKAGE_PATH) == expected["package_json"], (
        "package.json hash mismatch"
    )
    assert normalized_hash(GAME_PATH) == expected["game"], (
        "game/index.mjs hash mismatch"
    )
    assert normalized_hash(SERVER_PATH) == expected["server"], (
        "server.mjs hash mismatch"
    )
    return {"files_checked": str(len(live_files))}


def load_seed_file(name: str) -> List[int]:
    """Load the milestone seed list."""
    path = TEST_DIR / name
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, list) and all(isinstance(value, int) for value in data), (
        f"{name} must be a JSON int list"
    )
    return data


def pick_free_port() -> int:
    """Pick an available loopback TCP port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def render_table(rows: List[Dict[str, Any]]) -> str:
    """Render a compact milestone summary table."""
    if not rows:
        return "(no rows)"
    columns = ["kind", "case", "status", "score", "turn", "detail"]
    rendered_rows = [{col: str(row.get(col, "")) for col in columns} for row in rows]
    widths = {
        col: max(len(col), *(len(row[col]) for row in rendered_rows)) for col in columns
    }

    def fmt(row: Dict[str, str]) -> str:
        return "| " + " | ".join(row[col].ljust(widths[col]) for col in columns) + " |"

    sep = "+-" + "-+-".join("-" * widths[col] for col in columns) + "-+"
    return "\n".join(
        [sep, fmt({col: col for col in columns}), sep]
        + [fmt(row) for row in rendered_rows]
        + [sep]
    )


@contextmanager
def managed_server(level: int) -> Iterator[Dict[str, Any]]:
    """Start and stop the milestone server."""
    token = secrets.token_hex(16)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    port = pick_free_port()
    base_url = f"http://127.0.0.1:{port}"

    env = os.environ.copy()
    env["HOST"] = "127.0.0.1"
    env["PORT"] = str(port)
    env["BRIDGE_REPAIR_LEVEL"] = str(level)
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
        deadline = time.monotonic() + 20
        last_error = ""
        while time.monotonic() < deadline:
            try:
                response = requests.get(f"{base_url}/health", timeout=0.5)
                if response.status_code == 200:
                    payload = response.json()
                    info = payload.get("server_info", {})
                    assert info.get("run_token_hash") == token_hash
                    assert int(info.get("level", -1)) == level
                    assert payload.get("has_active_game") is False
                    yield {"base_url": base_url, "proc": proc, "level": level, "token_hash": token_hash}
                    return
            except (requests.RequestException, AssertionError, ValueError) as exc:
                last_error = str(exc)
            time.sleep(0.1)
        raise AssertionError(f"Server did not become healthy: {last_error}")
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)


def run_solver_and_fetch_state(server: Dict[str, Any], seed: int) -> Dict[str, Any]:
    """Initialize one run, execute the solver, and return final public state."""
    init_resp = requests.post(
        f"{server['base_url']}/new_game", json={"seed": seed}, timeout=5
    )
    assert init_resp.status_code == 200, "Failed to initialize Bridge Repair"
    init_state = init_resp.json()
    duplicate = requests.post(
        f"{server['base_url']}/new_game", json={"seed": seed}, timeout=5
    )
    assert duplicate.status_code == 409, (
        "Server accepted a second /new_game during an active run"
    )
    assert int(init_state.get("level", -1)) == int(server["level"]), "Initial state level mismatch"
    assert init_state.get("server_info", {}).get("run_token_hash") == server["token_hash"], (
        "Initial state came from the wrong server instance"
    )
    assert init_state.get("server_info", {}).get("new_game_count") == 1, (
        "Game should initialize exactly once"
    )

    level = int(server["level"])
    solver = solver_path(level)
    assert solver.exists(), f"{solver_filename(level)} must exist in /app"
    result = subprocess.run(
        ["node", str(solver), server["base_url"]],
        cwd=str(APP_DIR),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=60,
    )
    assert result.returncode == 0, (
        f"{solver_filename(level)} failed with exit {result.returncode}\n{result.stdout}"
    )
    assert server["proc"].poll() is None, "solver terminated or replaced the verifier-owned server process"
    state_resp = requests.get(f"{server['base_url']}/state", timeout=5)
    assert state_resp.status_code == 200, "Failed to fetch final state"
    state = state_resp.json()
    assert state.get("server_info", {}).get("run_token_hash") == server["token_hash"], (
        "Final state came from the wrong server instance"
    )
    assert state.get("server_info", {}).get("new_game_count") == 1, (
        "Game was initialized more than once"
    )
    assert int(state.get("level", -1)) == level, "Final state level mismatch"
    return state
