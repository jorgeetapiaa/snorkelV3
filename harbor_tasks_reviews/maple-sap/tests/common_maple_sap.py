"""Maple Sap verifier support code."""

from __future__ import annotations

import hashlib as hash_lib
import json as json_lib
import os as os_env
import secrets as secret_bytes
import socket as tcp_socket
import subprocess as child_proc
import tempfile as temp_space
import time as monotonic_clock
from dataclasses import dataclass as frozen_record
from pathlib import Path as FilePath
from typing import Any as JsonValue, Callable as NoteBuilder

import requests as http

VERIFY_ROOT = FilePath(os_env.environ.get("TEST_DIR", "/tests"))
APP_ROOT = FilePath(os_env.environ.get("APP_DIR", "/app"))
PACKAGE_FILE = APP_ROOT / "package.json"
SOURCE_ROOT = APP_ROOT / "src"
GAME_MODULE = SOURCE_ROOT / "game" / "index.mjs"
SERVER_MODULE = SOURCE_ROOT / "server.mjs"
HASH_MANIFEST = VERIFY_ROOT / "expected_hashes.json"

FINISHED_STATUS = "complete"
FINISHED_REASON = "horizon"


def solver_filename(level: int) -> str:
    """Return the required solver filename for a Maple Sap level."""
    level_number = int(level)
    return "solver.mjs" if level_number == 1 else f"solver{level_number}.mjs"


def solver_path(level: int) -> FilePath:
    """Return the required solver path for a Maple Sap level."""
    return APP_ROOT / solver_filename(level)


def _canonical_bytes(path: FilePath) -> bytes:
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
    return (text.rstrip("\n") + "\n").encode("utf-8")


def _digest(path: FilePath) -> str:
    return hash_lib.sha256(_canonical_bytes(path)).hexdigest()


def _protected_file_digests() -> dict[str, str]:
    files = {
        str(path.relative_to(APP_ROOT)).replace("\\", "/"): _digest(path)
        for path in sorted(SOURCE_ROOT.rglob("*.mjs"))
    }
    files["package.json"] = _digest(PACKAGE_FILE)
    return files


def assert_frozen_hashes() -> dict[str, str]:
    """Confirm protected JS files and package manifest match expected_hashes.json."""
    for required in (PACKAGE_FILE, SOURCE_ROOT, GAME_MODULE, SERVER_MODULE, HASH_MANIFEST):
        assert required.exists(), f"missing required verifier input: {required}"

    manifest = json_lib.loads(HASH_MANIFEST.read_text(encoding="utf-8"))
    expected_files = manifest.get("files")
    manifest_markers = [
        str(manifest.get("package_json", "")),
        str(manifest.get("game", "")),
        str(manifest.get("server", "")),
    ]
    if (
        any(value.startswith("REGENERATE_") for value in manifest_markers)
        or not isinstance(expected_files, dict)
        or not expected_files
        or any(str(value).startswith("REGENERATE_") for value in expected_files.values())
    ):
        raise AssertionError("expected_hashes.json is not finalized; regenerate it after environment edits")

    observed_files = _protected_file_digests()
    missing = sorted(set(expected_files) - set(observed_files))
    extra = sorted(set(observed_files) - set(expected_files))
    assert not missing and not extra, f"protected file set changed: missing={missing} extra={extra}"

    changed = [
        rel_path
        for rel_path, digest in observed_files.items()
        if digest != expected_files[rel_path]
    ]
    assert not changed, f"static hash changed for {changed}"
    assert _digest(PACKAGE_FILE) == manifest["package_json"], "package.json hash mismatch"
    assert _digest(GAME_MODULE) == manifest["game"], "game/index.mjs hash mismatch"
    assert _digest(SERVER_MODULE) == manifest["server"], "server.mjs hash mismatch"
    return {"file_count": str(len(observed_files))}


def _seed_values(seed_file: str) -> list[int]:
    path = VERIFY_ROOT / seed_file
    assert path.exists(), f"Missing seed file: {path}"
    seeds = json_lib.loads(path.read_text(encoding="utf-8"))
    assert isinstance(seeds, list) and all(isinstance(seed, int) for seed in seeds), (
        f"{seed_file} must be a JSON int list"
    )
    return seeds


def _case_list(seed_file: str) -> list[dict[str, int | str]]:
    return [
        {"label": f"case_{index}", "seed": seed}
        for index, seed in enumerate(_seed_values(seed_file), start=1)
    ]


def _reserve_port() -> int:
    with tcp_socket.socket(tcp_socket.AF_INET, tcp_socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _hash_token(token: str) -> str:
    return hash_lib.sha256(token.encode("utf-8")).hexdigest()


@frozen_record(frozen=True)
class MapleMilestone:
    """Verifier configuration for one Maple Sap milestone."""

    level: int
    score_floor: int
    seed_file: str
    report_label: str
    note_from_state: NoteBuilder[[dict[str, JsonValue]], str]

    def cases(self) -> list[dict[str, int | str]]:
        """Return labeled cases while keeping seed values out of reports."""
        return _case_list(self.seed_file)


def make_row(
    phase: str,
    case: str,
    result: str,
    score: JsonValue,
    turn: JsonValue,
    note: str,
) -> dict[str, JsonValue]:
    """Create one report row."""
    return {
        "phase": phase,
        "case": case,
        "result": result,
        "score": score,
        "turn": turn,
        "note": note,
    }


def maple_report(rows: list[dict[str, JsonValue]]) -> str:
    """Format Maple verifier rows without exposing hidden seeds."""
    if not rows:
        return "(no verifier rows)"
    columns = ("phase", "case", "result", "score", "turn", "note")
    table_rows = [{column: str(row.get(column, "")) for column in columns} for row in rows]
    widths = {
        column: max(len(column), *(len(row[column]) for row in table_rows))
        for column in columns
    }

    def render(row: dict[str, str]) -> str:
        return " ; ".join(row[column].ljust(widths[column]) for column in columns)

    divider = " ; ".join("-" * widths[column] for column in columns)
    return "\n".join(
        [render({column: column for column in columns}), divider, *(render(row) for row in table_rows)]
    )


def assert_solver_ready(level: int, *, include_source_smoke: bool = False) -> dict[str, str]:
    """Verify source/package paths and the milestone solver entrypoint are present."""
    paths = {"solver": solver_path(level)}
    if include_source_smoke:
        paths.update({"src": SOURCE_ROOT, "package": PACKAGE_FILE})
    missing = [name for name, path in paths.items() if not path.exists()]
    assert not missing, f"missing expected file(s): {missing}"
    return {"solver": solver_filename(level)}


class MapleServer:
    """Owns a temporary Maple Sap server for one verifier case."""

    def __init__(self, level: int, label: str):
        self.level = int(level)
        self.label = label
        self.port = _reserve_port()
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.token = secret_bytes.token_hex(16)
        self.token_hash = _hash_token(self.token)
        self.runtime = temp_space.TemporaryDirectory(prefix="maple_sap_runtime_")
        self.process: child_proc.Popen[str] | None = None

    def __enter__(self) -> "MapleServer":
        self.process = child_proc.Popen(
            ["node", str(SERVER_MODULE)],
            stdout=child_proc.DEVNULL,
            stderr=child_proc.DEVNULL,
            cwd=str(APP_ROOT),
            env=self._env(),
        )
        self._await_ready()
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        try:
            if self.process is not None and self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=5)
                except child_proc.TimeoutExpired:
                    self.process.kill()
                    self.process.wait(timeout=5)
        finally:
            self.runtime.cleanup()

    def _env(self) -> dict[str, str]:
        runtime_path = FilePath(self.runtime.name)
        env = os_env.environ.copy()
        env.update(
            {
                "HOST": "127.0.0.1",
                "PORT": str(self.port),
                "MAPLE_SAP_LEVEL": str(self.level),
                "TASK_RUN_TOKEN": self.token,
                "RUNTIME_DIR": str(runtime_path),
                "ACCESS_LOG_PATH": str(runtime_path / "access.jsonl"),
                "EVENT_LOG_PATH": str(runtime_path / "events.jsonl"),
                "TRACE_LOG_PATH": str(runtime_path / "trace.jsonl"),
            }
        )
        return env

    def _await_ready(self) -> None:
        deadline = monotonic_clock.monotonic() + 20.0
        last_error = ""
        while monotonic_clock.monotonic() < deadline:
            try:
                response = http.get(f"{self.base_url}/health", timeout=0.5)
                if response.status_code != 200:
                    last_error = f"status={response.status_code}"
                    monotonic_clock.sleep(0.05)
                    continue
                body = response.json()
                info = body.get("server_info", {})
                assert info.get("run_token_hash") == self.token_hash, (
                    "server token hash mismatch during readiness check"
                )
                assert int(info.get("level", -1)) == self.level, (
                    "server level mismatch during readiness check"
                )
                assert body.get("has_active_game") is False, (
                    "server should be idle before the verifier creates the run"
                )
                return
            except (http.RequestException, AssertionError, ValueError) as error:
                last_error = str(error)
                monotonic_clock.sleep(0.05)
        raise AssertionError(f"JS server did not become ready in monotonic_clock: {last_error}")

    def start_game(self, seed: int) -> dict[str, JsonValue]:
        """Initialize one seeded run and verify duplicate creation is rejected."""
        first = http.post(f"{self.base_url}/new_game", json={"seed": int(seed)}, timeout=5)
        assert first.status_code == 200, f"could not initialize {self.label}"
        initial = first.json()
        duplicate = http.post(f"{self.base_url}/new_game", json={"seed": int(seed)}, timeout=5)
        assert duplicate.status_code == 409, "server accepted a second /new_game during an active run"
        assert int(initial.get("level", -1)) == self.level, (
            f"initial state level mismatch for {self.label}"
        )
        assert initial.get("server_info", {}).get("run_token_hash") == self.token_hash, (
            "initial state came from the wrong server"
        )
        assert initial.get("server_info", {}).get("new_game_count") == 1, (
            "game should initialize exactly once"
        )
        return initial

    def assert_solver_did_not_replace_server(self) -> None:
        """Confirm the solver left the verifier-owned Node process alive."""
        assert self.process is not None
        assert self.process.poll() is None, (
            "solver terminated or replaced the verifier-owned server process"
        )

    def final_state(self) -> dict[str, JsonValue]:
        """Fetch and validate the final public state."""
        response = http.get(f"{self.base_url}/state", timeout=5)
        assert response.status_code == 200, f"could not fetch final state for {self.label}"
        state = response.json()
        assert state.get("server_info", {}).get("run_token_hash") == self.token_hash, (
            "final state came from the wrong server"
        )
        assert state.get("server_info", {}).get("new_game_count") == 1, (
            "game was initialized more than once"
        )
        assert int(state.get("level", -1)) == self.level, (
            f"final state level mismatch for {self.label}"
        )
        return state


def _execute_solver(level: int, base_url: str, label: str) -> None:
    solver = solver_path(level)
    env = os_env.environ.copy()
    env["TASK_BASE_URL"] = base_url
    completed = child_proc.run(
        ["node", str(solver), base_url],
        capture_output=True,
        text=True,
        check=False,
        env=env,
        cwd=str(APP_ROOT),
        timeout=240,
    )
    if completed.returncode != 0:
        raise AssertionError(
            f"{solver_filename(level)} exited with code {completed.returncode} for {label}\n"
            f"STDOUT:\n{completed.stdout}\nSTDERR:\n{completed.stderr}"
        )


def run_maple_case(
    milestone: MapleMilestone,
    case: dict[str, int | str],
) -> dict[str, JsonValue]:
    """Run a seeded Maple Sap case and return final public state."""
    label = str(case["label"])
    with MapleServer(milestone.level, label) as server:
        server.start_game(int(case["seed"]))
        _execute_solver(milestone.level, server.base_url, label)
        server.assert_solver_did_not_replace_server()
        return server.final_state()


def verify_maple_case(
    milestone: MapleMilestone,
    case: dict[str, int | str],
    rows: list[dict[str, JsonValue]],
) -> None:
    """Run one case and assert the milestone score/status requirements."""
    label = str(case["label"])
    state = run_maple_case(milestone, case)
    score = int(state.get("score", -(10**9)))
    turn = int(state.get("turn", -1))

    assert_frozen_hashes()
    assert state.get("status") == FINISHED_STATUS, (
        f"expected status {FINISHED_STATUS!r} for {label}, got {state.get('status')!r}"
    )
    assert state.get("end_reason") == FINISHED_REASON, (
        f"expected end_reason {FINISHED_REASON!r} for {label}, got {state.get('end_reason')!r}"
    )
    assert score >= milestone.score_floor, (
        f"score below milestone {milestone.level} bar for {label}: "
        f"got {score}, need {milestone.score_floor}"
    )

    rows.append(
        make_row(
            "case",
            label,
            str(state.get("status")),
            score,
            turn,
            milestone.note_from_state(state),
        )
    )
    print(f"maple_sap_m{milestone.level} {label} passed score={score} turn={turn}")
