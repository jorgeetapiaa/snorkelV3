"""Shared verifier helpers for the Theme Park milestone tests."""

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

EXPECTED_STATUS = "complete"
EXPECTED_END_REASON = "horizon"

HEALTH_TIMEOUT_SEC = 20.0


def solver_filename(level: int) -> str:
    """Return the solver filename for one milestone level."""
    return "solver.mjs" if int(level) == 1 else f"solver{int(level)}.mjs"


def solver_path(level: int) -> Path:
    """Return the solver path for one milestone level."""
    return APP_DIR / solver_filename(level)


def normalize_text(text: str) -> str:
    """Normalize source text before hashing protected files."""
    return text.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n") + "\n"


def normalized_hash(path: Path) -> str:
    """Return the normalized SHA-256 digest for one source path."""
    return hashlib.sha256(
        normalize_text(path.read_text(encoding="utf-8")).encode("utf-8")
    ).hexdigest()


def assert_frozen_hashes() -> Dict[str, int]:
    """Verify the solver did not edit protected simulator files."""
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
    return {"file_count": len(live_files)}


def load_seed_file(name: str) -> List[int]:
    """Load a JSON seed list for one milestone."""
    path = TEST_DIR / name
    assert path.exists(), f"Missing seed file: {path}"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, list) and all(isinstance(value, int) for value in data), (
        f"{name} must be a JSON int list"
    )
    return data


def labeled_cases(seeds: List[int]) -> List[Dict[str, int | str]]:
    """Attach stable labels to verifier seed cases."""
    return [
        {"label": f"case{i}", "seed": seed} for i, seed in enumerate(seeds, start=1)
    ]


def pick_free_port() -> int:
    """Pick an available loopback TCP port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def table(rows: List[Dict[str, Any]]) -> str:
    """Render a compact milestone result table."""
    if not rows:
        return "(no rows)"
    columns = ["phase", "case", "result", "score", "turn", "detail"]
    rendered = [{col: str(row.get(col, "")) for col in columns} for row in rows]
    widths = {
        col: max(len(col), *(len(row[col]) for row in rendered)) for col in columns
    }

    def fmt(row: Dict[str, str]) -> str:
        return "| " + " | ".join(row[col].ljust(widths[col]) for col in columns) + " |"

    sep = "+-" + "-+-".join("-" * widths[col] for col in columns) + "-+"
    return "\n".join(
        [
            sep,
            fmt({col: col for col in columns}),
            sep,
            "\n".join(fmt(row) for row in rendered),
            sep,
        ]
    )


def wait_for_health(base_url: str, token_hash: str, level: int) -> None:
    """Wait for the verifier-owned server to become healthy."""
    deadline = time.monotonic() + HEALTH_TIMEOUT_SEC
    last_error = ""
    while time.monotonic() < deadline:
        try:
            response = requests.get(f"{base_url}/health", timeout=0.5)
            if response.status_code == 200:
                payload = response.json()
                info = payload.get("server_info", {})
                assert info.get("run_token_hash") == token_hash, (
                    "server token hash mismatch"
                )
                assert int(info.get("level", -1)) == level, "server level mismatch"
                assert payload.get("has_active_game") is False, (
                    "server should not have an active game before initialization"
                )
                return
            last_error = f"status={response.status_code}"
        except (requests.RequestException, AssertionError, ValueError) as exc:
            last_error = str(exc)
        time.sleep(0.08)
    raise AssertionError(f"server did not become healthy: {last_error}")


def assert_public_shape(state: Dict[str, Any]) -> None:
    """Verify the public Theme Park payload stays solver-safe."""
    assert isinstance(state.get("rides"), list) and state["rides"], "state must expose rides"
    assert isinstance(state.get("workers"), list), "state must expose workers"
    assert isinstance(state.get("workers_summary"), dict), "state must expose workers_summary"
    assert isinstance(state.get("park"), dict), "state must expose park summary"
    rules = state.get("rules", {})
    assert rules.get("max_moves_per_turn") is not None, "rules must expose move limits"
    assert rules.get("onboarding_turns") is not None, "rules must expose onboarding_turns"


@contextmanager
def managed_server(level: int) -> Iterator[Dict[str, Any]]:
    """Start and stop the verifier-owned Theme Park server."""
    token = secrets.token_hex(16)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    port = pick_free_port()
    base_url = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    env["HOST"] = "127.0.0.1"
    env["PORT"] = str(port)
    env["THEME_PARK_LEVEL"] = str(level)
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
        wait_for_health(base_url, token_hash, level)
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


def run_case(server: Dict[str, Any], case: Dict[str, int | str]) -> Dict[str, Any]:
    """Initialize one seeded run, execute the solver, and return final state."""
    seed = int(case["seed"])
    init_resp = requests.post(
        f"{server['base_url']}/new_game", json={"seed": seed}, timeout=5
    )
    assert init_resp.status_code == 200, "failed to initialize Theme Park"
    init_state = init_resp.json()
    duplicate = requests.post(
        f"{server['base_url']}/new_game", json={"seed": seed}, timeout=5
    )
    assert duplicate.status_code == 409, (
        "server accepted a second /new_game during an active run"
    )
    init_info = init_state.get("server_info", {})
    assert init_info.get("run_token_hash") == server["token_hash"], (
        "initial state came from the wrong server"
    )
    assert init_info.get("new_game_count") == 1, "game should initialize exactly once"
    assert_public_shape(init_state)

    level = int(server["level"])
    solver = solver_path(level)
    env = os.environ.copy()
    env["TASK_BASE_URL"] = server["base_url"]
    proc = subprocess.run(
        ["node", str(solver), server["base_url"]],
        capture_output=True,
        text=True,
        check=False,
        timeout=420,
        env=env,
        cwd=str(APP_DIR),
    )
    if proc.returncode != 0:
        raise AssertionError(
            f"{solver_filename(level)} failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )

    assert server["proc"].poll() is None, (
        "solver terminated or replaced the verifier-owned server process"
    )
    response = requests.get(f"{server['base_url']}/state", timeout=5)
    assert response.status_code == 200, "failed to fetch final state"
    state = response.json()
    info = state.get("server_info", {})
    assert info.get("run_token_hash") == server["token_hash"], (
        "server instance swap detected"
    )
    assert info.get("new_game_count") == 1, "game was initialized more than once"
    assert int(state.get("level", -1)) == server["level"], (
        f"final level mismatch: {state.get('level')!r}"
    )
    assert_public_shape(state)
    return state
