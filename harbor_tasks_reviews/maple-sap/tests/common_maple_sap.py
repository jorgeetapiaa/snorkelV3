"""Shared verifier helpers for the Maple Sap milestone tests."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import shutil
import socket
import subprocess
import tempfile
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


def solver_filename(level: int) -> str:
    """Return the solver filename for one milestone level."""
    return "solver.mjs" if int(level) == 1 else f"solver{int(level)}.mjs"


def solver_path(level: int) -> Path:
    """Return the solver path for one milestone level."""
    return APP_DIR / solver_filename(level)


def _clean_text(raw: str) -> str:
    """Normalize source text before hashing."""
    return raw.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n") + "\n"


def _file_digest(path: Path) -> str:
    """Return a normalized SHA-256 digest for one file."""
    return hashlib.sha256(_clean_text(path.read_text(encoding="utf-8")).encode("utf-8")).hexdigest()


def assert_frozen_hashes() -> Dict[str, str]:
    """Confirm the shipped JS simulator and package manifest match expected_hashes.json."""
    assert PACKAGE_PATH.exists(), "package.json must exist in /app"
    assert SRC_ROOT.exists(), "src must exist in /app"
    assert GAME_PATH.exists(), "game/index.mjs must exist in /app/src/game"
    assert SERVER_PATH.exists(), "server.mjs must exist in /app/src"
    assert EXPECTED_HASH_PATH.exists(), f"Missing expected_hashes.json: {EXPECTED_HASH_PATH}"

    expected = json.loads(EXPECTED_HASH_PATH.read_text(encoding="utf-8"))
    expected_files = expected.get("files")
    if (
        str(expected.get("package_json", "")).startswith("REGENERATE_")
        or str(expected.get("game", "")).startswith("REGENERATE_")
        or str(expected.get("server", "")).startswith("REGENERATE_")
        or not isinstance(expected_files, dict)
        or not expected_files
        or any(str(value).startswith("REGENERATE_") for value in expected_files.values())
    ):
        raise AssertionError("expected_hashes.json is not finalized; regenerate it after environment edits")

    observed = {
        str(path.relative_to(APP_DIR)).replace("\\", "/"): _file_digest(path)
        for path in sorted(SRC_ROOT.rglob("*.mjs"))
    }
    observed["package.json"] = _file_digest(PACKAGE_PATH)

    assert set(observed) == set(expected_files), (
        f"Static file set changed. only_in_hashes={sorted(set(expected_files) - set(observed))} "
        f"only_in_app={sorted(set(observed) - set(expected_files))}"
    )
    for rel_path, digest in observed.items():
        assert digest == expected_files[rel_path], f"Static hash changed for {rel_path}"

    assert _file_digest(PACKAGE_PATH) == expected["package_json"], "package.json hash mismatch"
    assert _file_digest(GAME_PATH) == expected["game"], "game/index.mjs hash mismatch"
    assert _file_digest(SERVER_PATH) == expected["server"], "server.mjs hash mismatch"
    return {"file_count": str(len(observed))}


def label_cases(seeds: List[int]) -> List[Dict[str, int | str]]:
    """Attach stable public labels to deterministic verifier cases."""
    assert isinstance(seeds, list) and all(isinstance(value, int) for value in seeds), "case seeds must be integers"
    return [{"label": f"case_{index + 1}", "seed": seed} for index, seed in enumerate(seeds)]


def load_seed_file(name: str) -> List[int]:
    """Load a deterministic milestone seed list without exposing seed values in reports."""
    path = TEST_DIR / name
    assert path.exists(), f"Missing seed file: {path}"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, list) and all(isinstance(value, int) for value in data), f"{name} must be a JSON int list"
    return data


def loopback_port() -> int:
    """Bind and release a local port for the server process."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def case_sheet(rows: List[Dict[str, Any]]) -> str:
    """Format verifier rows without exposing hidden seeds."""
    if not rows:
        return "(no verifier rows)"
    columns = ["phase", "case", "result", "score", "turn", "note"]
    rendered_rows = [{col: str(row.get(col, "")) for col in columns} for row in rows]
    widths = {col: max(len(col), *(len(row[col]) for row in rendered_rows)) for col in columns}

    def line(row: Dict[str, str]) -> str:
        return " | ".join(row[col].ljust(widths[col]) for col in columns)

    rule = "-+-".join("-" * widths[col] for col in columns)
    return "\n".join([line({col: col for col in columns}), rule, *(line(row) for row in rendered_rows)])


def _wait_for_idle_server(base_url: str, level: int, token_hash: str) -> None:
    """Wait until the verifier-owned server is healthy and idle."""
    deadline = time.monotonic() + 20.0
    last_error = ""
    while time.monotonic() < deadline:
        try:
            response = requests.get(f"{base_url}/health", timeout=0.5)
            if response.status_code != 200:
                last_error = f"status={response.status_code}"
                time.sleep(0.05)
                continue
            body = response.json()
            info = body.get("server_info", {})
            assert info.get("run_token_hash") == token_hash, "server token hash mismatch during readiness check"
            assert int(info.get("level", -1)) == level, "server level mismatch during readiness check"
            assert body.get("has_active_game") is False, "server should be idle before the verifier creates the run"
            return
        except (requests.RequestException, AssertionError, ValueError) as exc:
            last_error = str(exc)
            time.sleep(0.05)
    raise AssertionError(f"JS server did not become ready in time: {last_error}")


@contextmanager
def managed_server(level: int) -> Iterator[Dict[str, Any]]:
    """Run a temporary Node server owned by this verifier case."""
    token = secrets.token_hex(16)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    port = loopback_port()
    base_url = f"http://127.0.0.1:{port}"
    runtime_dir = tempfile.mkdtemp(prefix="maple_sap_runtime_")
    env = os.environ.copy()
    env["HOST"] = "127.0.0.1"
    env["PORT"] = str(port)
    env["MAPLE_SAP_LEVEL"] = str(level)
    env["TASK_RUN_TOKEN"] = token
    env["RUNTIME_DIR"] = runtime_dir
    env["ACCESS_LOG_PATH"] = str(Path(runtime_dir) / "access.jsonl")
    env["EVENT_LOG_PATH"] = str(Path(runtime_dir) / "events.jsonl")
    env["TRACE_LOG_PATH"] = str(Path(runtime_dir) / "trace.jsonl")

    proc = subprocess.Popen(
        ["node", str(SERVER_PATH)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        cwd=str(APP_DIR),
        env=env,
    )
    try:
        _wait_for_idle_server(base_url, level, token_hash)
        yield {"url": base_url, "process": proc, "level": level, "token_hash": token_hash}
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
        shutil.rmtree(runtime_dir, ignore_errors=True)

def run_case_to_state(server: Dict[str, Any], case: Dict[str, int | str]) -> Dict[str, Any]:
    """Create the verifier-owned run, execute the level-specific solver, and return the final state."""
    base_url = str(server["url"])
    seed = int(case["seed"])
    label = str(case["label"])

    first = requests.post(f"{base_url}/new_game", json={"seed": seed}, timeout=5)
    assert first.status_code == 200, f"could not initialize {label}"
    initial = first.json()
    duplicate = requests.post(f"{base_url}/new_game", json={"seed": seed}, timeout=5)
    assert duplicate.status_code == 409, "server accepted a second /new_game during an active run"
    assert int(initial.get("level", -1)) == int(server["level"]), f"initial state level mismatch for {label}"
    assert initial.get("server_info", {}).get("run_token_hash") == server["token_hash"], "initial state came from the wrong server"
    assert initial.get("server_info", {}).get("new_game_count") == 1, "game should initialize exactly once"

    level = int(server["level"])
    solver = solver_path(level)
    env = os.environ.copy()
    env["TASK_BASE_URL"] = base_url
    proc = subprocess.run(
        ["node", str(solver), base_url],
        capture_output=True,
        text=True,
        check=False,
        env=env,
        cwd=str(APP_DIR),
        timeout=240,
    )
    if proc.returncode != 0:
        raise AssertionError(
            f"{solver_filename(level)} exited with code {proc.returncode} for {label}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )

    assert server["process"].poll() is None, "solver terminated or replaced the verifier-owned server process"
    final = requests.get(f"{base_url}/state", timeout=5)
    assert final.status_code == 200, f"could not fetch final state for {label}"
    state = final.json()
    assert state.get("server_info", {}).get("run_token_hash") == server["token_hash"], "final state came from the wrong server"
    assert state.get("server_info", {}).get("new_game_count") == 1, "game was initialized more than once"
    assert int(state.get("level", -1)) == int(server["level"]), f"final state level mismatch for {label}"
    return state
