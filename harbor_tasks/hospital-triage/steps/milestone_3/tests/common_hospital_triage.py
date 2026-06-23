"""Hospital Triage verifier harness."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import socket
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import requests

TEST_DIR = Path(os.environ.get("TEST_DIR", "/tests"))
APP_DIR = Path(os.environ.get("APP_DIR", "/app"))
PACKAGE_PATH = APP_DIR / "package.json"
SRC_ROOT = APP_DIR / "src"
GAME_PATH = SRC_ROOT / "game" / "index.mjs"
SERVER_PATH = SRC_ROOT / "server.mjs"
EXPECTED_HASH_PATH = TEST_DIR / "expected_hashes.json"
EXPECTED_STATUS = "complete"
EXPECTED_END_REASON = "submitted_strategy"
HEALTH_TIMEOUT_SEC = 20.0
SOLVER_TIMEOUT_SEC = 360.0


def solver_filename(level: int) -> str:
    """Return the solver file expected for one milestone level."""
    numeric = int(level)
    return "solver.mjs" if numeric == 1 else f"solver{numeric}.mjs"


def solver_path(level: int) -> Path:
    """Return the absolute solver path for one milestone level."""
    return APP_DIR / solver_filename(level)


def _normalized_source(path: Path) -> bytes:
    content = path.read_text(encoding="utf-8")
    unix_text = content.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")
    return f"{unix_text}\n".encode("utf-8")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(_normalized_source(path)).hexdigest()


def _source_inventory() -> dict[str, str]:
    inventory = {
        str(path.relative_to(APP_DIR)).replace("\\", "/"): _sha256_file(path)
        for path in sorted(SRC_ROOT.rglob("*.mjs"))
    }
    inventory["package.json"] = _sha256_file(PACKAGE_PATH)
    return inventory


def assert_frozen_hashes() -> dict[str, int]:
    """Verify protected simulator files still match the shipped manifest."""
    missing = [
        path
        for path in (PACKAGE_PATH, SRC_ROOT, GAME_PATH, SERVER_PATH, EXPECTED_HASH_PATH)
        if not path.exists()
    ]
    assert not missing, f"missing protected verifier input(s): {missing}"
    expected = json.loads(EXPECTED_HASH_PATH.read_text(encoding="utf-8"))
    expected_files = expected.get("files")
    if (
        str(expected.get("package_json", "")).startswith("REGENERATE")
        or str(expected.get("game", "")).startswith("REGENERATE")
        or str(expected.get("server", "")).startswith("REGENERATE")
        or not isinstance(expected_files, dict)
        or not expected_files
        or any(str(digest).startswith("REGENERATE") for digest in expected_files.values())
    ):
        raise AssertionError("expected_hashes.json is not finalized; regenerate after environment edits")
    observed = _source_inventory()
    expected_names = set(expected_files)
    observed_names = set(observed)
    assert observed_names == expected_names, (
        f"protected source set mismatch: missing={sorted(expected_names - observed_names)} "
        f"unexpected={sorted(observed_names - expected_names)}"
    )
    mismatches = [
        rel_path
        for rel_path, digest in observed.items()
        if digest != expected_files[rel_path]
    ]
    assert not mismatches, f"protected source hash mismatch: {mismatches}"
    assert _sha256_file(PACKAGE_PATH) == expected["package_json"], "package.json hash mismatch"
    assert _sha256_file(GAME_PATH) == expected["game"], "game/index.mjs hash mismatch"
    assert _sha256_file(SERVER_PATH) == expected["server"], "server.mjs hash mismatch"
    return {"file_count": len(observed)}


def _read_seed_list(filename: str) -> list[int]:
    path = TEST_DIR / filename
    assert path.exists(), f"missing seed file: {path}"
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(payload, list) and all(isinstance(seed, int) for seed in payload), (
        f"{filename} must be a JSON list of integers"
    )
    return payload


def _case_records(seed_file: str) -> list[dict[str, int | str]]:
    return [
        {"label": f"case{index}", "seed": seed}
        for index, seed in enumerate(_read_seed_list(seed_file), start=1)
    ]


def _free_loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def canonical_strategy(strategy: dict[str, Any] | None) -> str:
    """Normalize a submitted strategy for order-insensitive comparison."""
    data = strategy or {}
    weights = data.get("weights") or {}
    normalized = {
        "department_priority": list(data.get("department_priority") or []),
        "clinician_assignments": dict(data.get("clinician_assignments") or {}),
        "weights": {str(key): float(value) for key, value in weights.items()},
        "rotation_batch_size": data.get("rotation_batch_size"),
    }
    return json.dumps(normalized, sort_keys=True)


@dataclass(frozen=True)
class HospitalTriageMilestone:
    """Milestone-specific verifier configuration."""

    level: int
    minimum_score: int
    seed_file: str
    report_name: str
    ledger_detail: Callable[[dict[str, Any]], str]
    forbidden_strategy: dict[str, Any] | None = None

    def cases(self) -> list[dict[str, int | str]]:
        """Return labeled hidden-seed cases for pytest parametrization."""
        return _case_records(self.seed_file)


def result_row(phase: str, case: str, result: str, score: Any, cleared: Any, detail: str) -> dict[str, Any]:
    """Build one pytest ledger row."""
    return {
        "phase": phase,
        "case": case,
        "result": result,
        "score": score,
        "cleared": cleared,
        "detail": detail,
    }


def ledger_text(rows: list[dict[str, Any]]) -> str:
    """Render milestone rows as aligned text."""
    if not rows:
        return "(no rows)"
    headings = ("phase", "case", "result", "score", "cleared", "detail")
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


def assert_solver_bundle(level: int) -> dict[str, str]:
    """Verify the JS simulator, package, and solver entrypoint are present."""
    expected_paths = {
        "src": SRC_ROOT,
        "package": PACKAGE_PATH,
        "game": GAME_PATH,
        "server": SERVER_PATH,
        "solver": solver_path(level),
    }
    absent = [name for name, path in expected_paths.items() if not path.exists()]
    assert not absent, f"missing required file(s): {absent}"
    return {"solver": solver_filename(level)}


class HospitalTriageServer:
    """Verifier-owned Hospital Triage server process for one case."""

    def __init__(self, level: int):
        self.level = int(level)
        self.token = secrets.token_hex(16)
        self.token_hash = _token_hash(self.token)
        self.port = _free_loopback_port()
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.process: subprocess.Popen[str] | None = None

    def __enter__(self) -> "HospitalTriageServer":
        self.process = subprocess.Popen(
            ["node", str(SERVER_PATH)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            cwd=str(APP_DIR),
            env=self._environment(),
        )
        self._wait_until_idle()
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        if self.process is None or self.process.poll() is not None:
            return
        self.process.terminate()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait(timeout=5)

    def _environment(self) -> dict[str, str]:
        runtime_dir = APP_DIR / "runtime"
        env = os.environ.copy()
        env.update(
            {
                "HOST": "127.0.0.1",
                "PORT": str(self.port),
                "HOSPITAL_TRIAGE_LEVEL": str(self.level),
                "TASK_RUN_TOKEN": self.token,
                "RUNTIME_DIR": str(runtime_dir),
                "ACCESS_LOG_PATH": str(runtime_dir / "access.jsonl"),
                "EVENT_LOG_PATH": str(runtime_dir / "events.jsonl"),
                "TRACE_LOG_PATH": str(runtime_dir / "trace.jsonl"),
            }
        )
        return env

    def _wait_until_idle(self) -> None:
        deadline = time.monotonic() + HEALTH_TIMEOUT_SEC
        last_error = ""
        while time.monotonic() < deadline:
            try:
                response = requests.get(f"{self.base_url}/health", timeout=0.5)
                if response.status_code != 200:
                    last_error = f"status={response.status_code}"
                    time.sleep(0.08)
                    continue
                payload = response.json()
                info = payload.get("server_info", {})
                assert info.get("run_token_hash") == self.token_hash, "server token hash mismatch"
                assert int(info.get("level", -1)) == self.level, "server level mismatch"
                assert payload.get("has_active_game") is False, (
                    "server should not have an active run before initialization"
                )
                return
            except (requests.RequestException, AssertionError, ValueError) as error:
                last_error = str(error)
                time.sleep(0.08)
        raise AssertionError(f"server did not become healthy: {last_error}")

    def post_new_game(self, seed: int) -> requests.Response:
        """Create a seeded Hospital Triage run on the verifier-owned server."""
        return requests.post(f"{self.base_url}/new_game", json={"seed": int(seed)}, timeout=5)

    def get_state(self) -> dict[str, Any]:
        """Fetch the current public Hospital Triage state."""
        response = requests.get(f"{self.base_url}/state", timeout=5)
        assert response.status_code == 200, "failed to fetch final state"
        return response.json()

    def assert_still_running(self) -> None:
        """Confirm the solver did not terminate or replace the verifier server."""
        assert self.process is not None
        assert self.process.poll() is None, (
            "solver terminated or replaced the verifier-owned server process"
        )


def _run_solver(level: int, base_url: str) -> None:
    solver = solver_path(level)
    env = os.environ.copy()
    env["TASK_BASE_URL"] = base_url
    completed = subprocess.run(
        ["node", str(solver), base_url],
        capture_output=True,
        text=True,
        check=False,
        timeout=SOLVER_TIMEOUT_SEC,
        env=env,
        cwd=str(APP_DIR),
    )
    if completed.returncode != 0:
        raise AssertionError(
            f"{solver_filename(level)} failed:\nSTDOUT:\n{completed.stdout}\nSTDERR:\n{completed.stderr}"
        )


def run_hospital_triage_case(
    milestone: HospitalTriageMilestone,
    case: dict[str, int | str],
) -> dict[str, Any]:
    """Initialize one case, execute the solver, and return the final public state."""
    seed = int(case["seed"])
    with HospitalTriageServer(milestone.level) as server:
        initial_response = server.post_new_game(seed)
        assert initial_response.status_code == 200, "failed to initialize Hospital Triage"
        initial_state = initial_response.json()
        second_response = server.post_new_game(seed)
        assert second_response.status_code == 409, (
            "server accepted a second /new_game during an active run"
        )
        initial_info = initial_state.get("server_info", {})
        assert initial_info.get("run_token_hash") == server.token_hash, (
            "initial state came from the wrong server"
        )
        assert initial_info.get("new_game_count") == 1, "run should initialize exactly once"
        _run_solver(milestone.level, server.base_url)
        server.assert_still_running()
        final_state = server.get_state()
        final_info = final_state.get("server_info", {})
        assert final_info.get("run_token_hash") == server.token_hash, "server instance swap detected"
        assert final_info.get("new_game_count") == 1, "run was initialized more than once"
        assert int(final_state.get("level", -1)) == milestone.level, (
            f"final level mismatch: {final_state.get('level')!r}"
        )
        return final_state


def verify_hospital_triage_case(
    milestone: HospitalTriageMilestone,
    case: dict[str, int | str],
    rows: list[dict[str, Any]],
) -> None:
    """Run and score one milestone case."""
    label = str(case["label"])
    state = run_hospital_triage_case(milestone, case)
    score = int(state.get("score", -(10**9)))
    assert_frozen_hashes()
    if milestone.forbidden_strategy is not None:
        submitted = state.get("last_strategy")
        assert submitted is not None, f"final state is missing last_strategy for {label}"
        assert canonical_strategy(submitted) != canonical_strategy(milestone.forbidden_strategy), (
            f"submitted strategy for {label} matches the unmodified sample plan; "
            "inspect the run and submit your own optimized strategy"
        )
    assert state.get("status") == EXPECTED_STATUS, (
        f"expected status {EXPECTED_STATUS!r} for {label}"
    )
    assert state.get("end_reason") == EXPECTED_END_REASON, (
        f"expected end_reason {EXPECTED_END_REASON!r} for {label}"
    )
    assert score >= milestone.minimum_score, (
        f"score below milestone {milestone.level} bar for {label}: "
        f"got {score}, need {milestone.minimum_score}"
    )
    tournament = state.get("tournament", {}) or {}
    rows.append(
        result_row(
            "case",
            label,
            str(state.get("status")),
            score,
            tournament.get("cleared", "-"),
            milestone.ledger_detail(tournament),
        )
    )
    print(
        f"hospital_triage_m{milestone.level} {label} passed score={score} "
        f"cleared={tournament.get('cleared')} deterioration={tournament.get('deterioration_events')}"
    )
