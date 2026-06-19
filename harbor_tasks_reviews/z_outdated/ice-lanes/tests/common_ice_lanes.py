"""Shared verifier helpers for the Ice Lanes milestone tests."""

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
SOLVER_PATH = APP_DIR / "solver.mjs"
EXPECTED_HASH_PATH = TEST_DIR / "expected_hashes.json"

STATUS_EXPECTED = "complete"
END_REASON_EXPECTED = "horizon"

HEALTH_READY_TIMEOUT_SEC = 20.0
HEALTH_REQUEST_TIMEOUT_SEC = 0.5
HEALTH_INITIAL_BACKOFF_SEC = 0.05
HEALTH_MAX_BACKOFF_SEC = 0.5
HEALTH_BACKOFF_MULTIPLIER = 1.6


def normalize_text(text: str) -> str:
    """Normalize newlines before hashing source files."""
    return text.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n") + "\n"


def normalized_hash(path: Path) -> str:
    """Return a normalized SHA-256 digest for a source path."""
    return hashlib.sha256(
        normalize_text(path.read_text(encoding="utf-8")).encode("utf-8")
    ).hexdigest()


def assert_frozen_hashes() -> Dict[str, str]:
    """Verify solver code did not modify protected environment files."""
    assert PACKAGE_PATH.exists(), "package.json must exist in /app"
    assert SRC_ROOT.exists(), "src must exist in /app"
    assert GAME_PATH.exists(), "game/index.mjs must exist in /app/src/game"
    assert SERVER_PATH.exists(), "server.mjs must exist in /app/src"
    assert EXPECTED_HASH_PATH.exists(), (
        f"Missing expected hashes manifest: {EXPECTED_HASH_PATH}"
    )

    expected = json.loads(EXPECTED_HASH_PATH.read_text(encoding="utf-8"))
    expected_files = expected.get("files")
    if (
        str(expected.get("package_json", "")).startswith("REGENERATE_")
        or str(expected.get("game", "")).startswith("REGENERATE_")
        or str(expected.get("server", "")).startswith("REGENERATE_")
        or not isinstance(expected_files, dict)
        or not expected_files
        or any(
            str(value).startswith("REGENERATE_") for value in expected_files.values()
        )
    ):
        raise AssertionError(
            "expected_hashes.json is not finalized; regenerate it after environment edits"
        )

    live_files = {
        str(path.relative_to(APP_DIR)).replace("\\", "/"): normalized_hash(path)
        for path in sorted(SRC_ROOT.rglob("*.mjs"))
    }
    live_files["package.json"] = normalized_hash(PACKAGE_PATH)

    assert set(live_files) == set(expected_files), (
        f"Frozen/live source file mismatch. expected_only={sorted(set(expected_files) - set(live_files))} "
        f"live_only={sorted(set(live_files) - set(expected_files))}"
    )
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
    """Load the verifier seed list for a milestone."""
    path = TEST_DIR / name
    assert path.exists(), f"Missing seed file: {path}"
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
    """Render a compact verifier summary table."""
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
        [
            sep,
            fmt({col: col for col in columns}),
            sep,
            "\n".join(fmt(row) for row in rendered_rows),
            sep,
        ]
    )


def _sleep_health_backoff(backoff: float, deadline: float) -> float:
    """Sleep with bounded exponential backoff."""
    remaining = deadline - time.monotonic()
    if remaining > 0:
        time.sleep(min(backoff, remaining))
    return min(backoff * HEALTH_BACKOFF_MULTIPLIER, HEALTH_MAX_BACKOFF_SEC)


def _health_ready(base_url: str, level: int, token_hash: str) -> None:
    """Wait until the verifier-owned server is healthy."""
    last_error = ""
    deadline = time.monotonic() + HEALTH_READY_TIMEOUT_SEC
    backoff = HEALTH_INITIAL_BACKOFF_SEC

    while time.monotonic() < deadline:
        try:
            remaining = deadline - time.monotonic()
            response = requests.get(
                f"{base_url}/health",
                timeout=min(HEALTH_REQUEST_TIMEOUT_SEC, max(0.05, remaining)),
            )
            if response.status_code != 200:
                last_error = f"status={response.status_code}"
                backoff = _sleep_health_backoff(backoff, deadline)
                continue
            payload = response.json()
            info = payload.get("server_info", {})
            assert info.get("run_token_hash") == token_hash, (
                "Server token hash mismatch during health check"
            )
            assert int(info.get("level", -1)) == level, (
                "Server level mismatch during health check"
            )
            assert payload.get("has_active_game") is False, (
                "Server should not have an active game before initialization"
            )
            return
        except (requests.RequestException, AssertionError, ValueError) as exc:
            last_error = str(exc)
            backoff = _sleep_health_backoff(backoff, deadline)

    raise AssertionError(
        f"Verifier-owned server did not become healthy before verification: {last_error}"
    )


@contextmanager
def managed_server(level: int) -> Iterator[Dict[str, Any]]:
    """Start and stop the verifier-owned Ice Lanes server."""
    token = secrets.token_hex(16)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    port = pick_free_port()
    base_url = f"http://127.0.0.1:{port}"

    env = os.environ.copy()
    env["HOST"] = "127.0.0.1"
    env["PORT"] = str(port)
    env["ICE_LANES_LEVEL"] = str(level)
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
        _health_ready(base_url, level, token_hash)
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


def run_solver_and_fetch_state(server: Dict[str, Any], seed: int) -> Dict[str, Any]:
    """Initialize the verifier-owned run, execute the solver, and return final public state."""
    init_resp = requests.post(
        f"{server['base_url']}/new_game", json={"seed": seed}, timeout=5
    )
    assert init_resp.status_code == 200, (
        "Failed to initialize Ice Lanes on verifier-owned server"
    )
    init_state = init_resp.json()
    duplicate = requests.post(
        f"{server['base_url']}/new_game", json={"seed": seed}, timeout=5
    )
    assert duplicate.status_code == 409, (
        "Server accepted a second /new_game during an active run"
    )
    assert int(init_state.get("level", -1)) == server["level"], (
        f"Initial state level mismatch: {init_state.get('level')!r}"
    )
    assert (
        init_state.get("server_info", {}).get("run_token_hash") == server["token_hash"]
    ), "Initial state came from the wrong server instance"
    assert init_state.get("server_info", {}).get("new_game_count") == 1, (
        "Game should initialize exactly once"
    )

    env = os.environ.copy()
    env["TASK_BASE_URL"] = server["base_url"]
    proc = subprocess.run(
        ["node", str(SOLVER_PATH), server["base_url"]],
        capture_output=True,
        text=True,
        check=False,
        timeout=420,
        env=env,
        cwd=str(APP_DIR),
    )
    if proc.returncode != 0:
        raise AssertionError(
            f"solver.mjs failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )

    assert server["proc"].poll() is None, (
        "solver.mjs terminated or replaced the verifier-owned server process"
    )
    response = requests.get(f"{server['base_url']}/state", timeout=2)
    assert response.status_code == 200, (
        "Failed to get final state from verifier-owned server"
    )
    state = response.json()
    assert state.get("server_info", {}).get("run_token_hash") == server["token_hash"], (
        "Final state came from the wrong server instance"
    )
    assert state.get("server_info", {}).get("new_game_count") == 1, (
        "Game was initialized more than once"
    )
    assert int(state.get("level", -1)) == server["level"], (
        f"Final state level mismatch: {state.get('level')!r}"
    )
    return state
