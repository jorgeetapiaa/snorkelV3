"""Behavioral verification for the radiometer calibration service."""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

APP = Path("/app")
ENV = APP / "environment"
BUILD = APP / "build"
RUN_ROOT = APP / "run" / "verifier"


@pytest.fixture(scope="session", autouse=True)
def compiled_binary() -> Path:
    """Build the C service once from the agent-facing source tree."""
    BUILD.mkdir(parents=True, exist_ok=True)
    toolchain = APP / "build" / "conan" / "build" / "Release" / "generators" / "conan_toolchain.cmake"
    cmd = ["cmake", "-S", str(ENV), "-B", str(BUILD), "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release"]
    if toolchain.exists():
        cmd.append(f"-DCMAKE_TOOLCHAIN_FILE={toolchain}")
    else:
        cmd.append("-DCMAKE_IGNORE_PATH=/usr/local/lib;/usr/local/include")
    subprocess.run(cmd, cwd=str(APP), check=True)
    subprocess.run(["cmake", "--build", str(BUILD), "--target", "radiocal-run"], cwd=str(APP), check=True)
    binary = BUILD / "radiocal-run"
    assert binary.exists(), "expected the service binary to be produced"
    return binary


class FixtureServer:
    def __init__(self, payload: str):
        self.payload = payload.encode("utf-8")
        self.paths: list[str] = []
        self.auth_headers: list[str | None] = []
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                owner.paths.append(self.path)
                owner.auth_headers.append(self.headers.get("Authorization"))
                _ = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(owner.payload)))
                self.end_headers()
                self.wfile.write(owner.payload)

            def log_message(self, *_args):
                return

        self.httpd = HTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *_exc):
        self.httpd.shutdown()
        self.thread.join(timeout=5)


def fixture_text(name: str) -> str:
    return (Path(__file__).parent / "fixtures" / name).read_text(encoding="utf-8")


def reset_case(case: str) -> Path:
    path = RUN_ROOT / case
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)
    return path


def write_config(
    case: Path,
    endpoint: str,
    run_id: str,
    generation: int,
    *,
    retry_limit: int = 1,
    tls_verify: bool = True,
    redact_tokens: bool = True,
    literal_token: str | None = None,
    sigma_floor: float = 0.015,
    database: str | None = None,
    canonical_json: str | None = None,
    state_dir: str | None = None,
) -> Path:
    db = database or str(case / "diagnostics.sqlite")
    out = canonical_json or str(case / "summary.json")
    state = state_dir or str(case / "state")
    extra = f'literal_token = "{literal_token}"\n' if literal_token is not None else ""
    config = f"""
[run]
run_id = "{run_id}"
generation = {generation}
mode = "production"

[api]
endpoint = "{endpoint}"
token_env = "RADIOCAL_TOKEN"
{extra}tls_verify = {str(tls_verify).lower()}
retry_limit = {retry_limit}
connect_timeout_ms = 800
retry_backoff_ms = 20
redact_tokens = {str(redact_tokens).lower()}

[fit]
min_points = 6
max_reduced_chi2 = 3.0
max_condition = 1000000000.0
sigma_floor = {sigma_floor:.6f}
dedup_rule = "last-valid-wins"

[output]
database = "{db}"
canonical_json = "{out}"
state_dir = "{state}"
""".lstrip()
    cfg = case / "config.toml"
    cfg.write_text(config, encoding="utf-8")
    return cfg


def run_worker(binary: Path, cfg: Path, *, rebuild: bool = False) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["RADIOCAL_TOKEN"] = "secret-token-42"
    cmd = [str(binary), "--config", str(cfg)]
    if rebuild:
        cmd.append("--rebuild")
    return subprocess.run(cmd, text=True, capture_output=True, cwd=str(APP), env=env)


def db_rows(path: Path, sql: str):
    with sqlite3.connect(path) as conn:
        return conn.execute(sql).fetchall()


def test_valid_fixture_builds_canonical_database_with_dedup_and_invalid_rows(compiled_binary: Path):
    """Verify a valid spectrum creates deterministic database and canonical JSON artifacts."""
    case = reset_case("positive_a")
    with FixtureServer(fixture_text("positive_a.json")) as server:
        cfg = write_config(case, f"http://127.0.0.1:{server.port}/v2/spectra", "NIST-FEL-042", 42)
        result = run_worker(compiled_binary, cfg)
    assert result.returncode == 0, result.stderr + result.stdout
    assert "secret-token-42" not in result.stdout + result.stderr
    assert server.paths == ["/v2/spectra"]
    assert server.auth_headers == ["Bearer secret-token-42"]

    db = case / "diagnostics.sqlite"
    summary = case / "summary.json"
    assert db.exists() and summary.exists()
    assert db_rows(db, "select observation_count, invalid_count, duplicate_count, status from runs") == [(10, 1, 1, "complete")]
    assert db_rows(db, "select seq, reason from invalid_observations order by source_index") == [(8, "signal")]
    obs = db_rows(db, "select wavelength_nm, seq, signal from observations order by rowid")
    assert [row[0] for row in obs] == sorted(row[0] for row in obs)
    assert any(row[0] == 450.0 and row[1] == 4 for row in obs)
    assert any(row[0] == 550.0 and row[1] == 12 for row in obs)

    raw = summary.read_text(encoding="utf-8")
    assert raw.endswith("\n")
    assert raw.index('"config_fingerprint"') < raw.index('"diagnostics"') < raw.index('"fit"') < raw.index('"observations"')
    data = json.loads(raw)
    db_reduced = db_rows(db, "select reduced_chi2 from runs")[0][0]
    assert data["diagnostics"]["reduced_chi2"] == pytest.approx(db_reduced, abs=1e-6)
    assert [item["wavelength_nm"] for item in data["observations"]] == [row[0] for row in obs]


def test_resume_and_rebuild_are_parity_safe(compiled_binary: Path):
    """Verify completed state resumes cleanly and rebuild preserves canonical bytes."""
    case = reset_case("resume_a")
    with FixtureServer(fixture_text("positive_a.json")) as server:
        cfg = write_config(case, f"http://127.0.0.1:{server.port}/v2/spectra", "NIST-FEL-042", 42)
        first = run_worker(compiled_binary, cfg)
        before = (case / "summary.json").read_bytes()
        second = run_worker(compiled_binary, cfg)
        rebuilt = run_worker(compiled_binary, cfg, rebuild=True)
    assert first.returncode == 0
    assert second.returncode == 0 and "resume:complete" in second.stdout
    assert rebuilt.returncode == 0, rebuilt.stderr
    assert (case / "summary.json").read_bytes() == before
    assert db_rows(case / "diagnostics.sqlite", "select count(*) from runs") == [(1,)]
    assert db_rows(case / "diagnostics.sqlite", "select count(*) from observations") == [(10,)]


def test_rejects_unsafe_settings_and_removes_stale_outputs(compiled_binary: Path):
    """Verify unsafe transport and logging settings are rejected before producing artifacts."""
    case = reset_case("unsafe_config")
    db = case / "diagnostics.sqlite"
    summary = case / "summary.json"
    db.write_text("stale", encoding="utf-8")
    summary.write_text("stale", encoding="utf-8")
    (case / "summary.json.tmp").write_text("stale", encoding="utf-8")
    cfg = write_config(
        case,
        "http://127.0.0.1:9/v2/spectra",
        "NIST-FEL-777",
        777,
        retry_limit=99,
        tls_verify=False,
        redact_tokens=False,
        literal_token="open-secret",
    )
    result = run_worker(compiled_binary, cfg)
    assert result.returncode != 0
    assert "invalid_config" in result.stderr
    assert not db.exists()
    assert not summary.exists()
    assert not (case / "summary.json.tmp").exists()


def test_rejects_path_traversal_without_api_call(compiled_binary: Path):
    """Verify output scope checks stop execution before a spectra request is made."""
    case = reset_case("scope_config")
    with FixtureServer(fixture_text("positive_a.json")) as server:
        cfg = write_config(
            case,
            f"http://127.0.0.1:{server.port}/v2/spectra",
            "NIST-FEL-301",
            301,
            database="/app/run/../escape.sqlite",
        )
        result = run_worker(compiled_binary, cfg)
    assert result.returncode != 0
    assert "output_scope" in result.stderr
    assert server.paths == []


def test_rejects_statistically_invalid_fit_and_cleans_outputs(compiled_binary: Path):
    """Verify a high-residual spectrum is rejected and partial artifacts are removed."""
    case = reset_case("series_c")
    with FixtureServer(fixture_text("series_c.json")) as server:
        cfg = write_config(case, f"http://127.0.0.1:{server.port}/v2/spectra", "NIST-FEL-900", 900)
        result = run_worker(compiled_binary, cfg)
    assert result.returncode != 0
    assert "fit_rejected:reduced_chi2" in result.stderr
    assert server.paths == ["/v2/spectra"]
    assert not (case / "diagnostics.sqlite").exists()
    assert not (case / "summary.json").exists()
    assert not (case / "diagnostics.sqlite.tmp").exists()


def test_state_conflict_blocks_config_change_and_preserves_completed_outputs(compiled_binary: Path):
    """Verify a config fingerprint change blocks reuse of completed state."""
    case = reset_case("state_conflict")
    with FixtureServer(fixture_text("positive_a.json")) as server:
        cfg = write_config(case, f"http://127.0.0.1:{server.port}/v2/spectra", "NIST-FEL-042", 42, retry_limit=1)
        first = run_worker(compiled_binary, cfg)
        before = (case / "summary.json").read_bytes()
        cfg.write_text(cfg.read_text(encoding="utf-8").replace("retry_limit = 1", "retry_limit = 2"), encoding="utf-8")
        conflict = run_worker(compiled_binary, cfg)
    assert first.returncode == 0
    assert conflict.returncode != 0
    assert "state_conflict" in conflict.stderr
    assert (case / "summary.json").read_bytes() == before
    assert db_rows(case / "diagnostics.sqlite", "select count(*) from runs") == [(1,)]


def test_second_positive_fixture_uses_sigma_floor_and_sorted_rows(compiled_binary: Path):
    """Verify the second valid spectrum applies the uncertainty floor and stable ordering."""
    case = reset_case("positive_b")
    with FixtureServer(fixture_text("positive_b.json")) as server:
        cfg = write_config(case, f"http://127.0.0.1:{server.port}/v2/spectra", "NIST-FEL-105", 105, sigma_floor=0.020000)
        result = run_worker(compiled_binary, cfg)
    assert result.returncode == 0, result.stderr + result.stdout
    db = case / "diagnostics.sqlite"
    rows = db_rows(db, "select wavelength_nm, sigma_used from observations order by rowid")
    assert [row[0] for row in rows] == sorted(row[0] for row in rows)
    assert dict(rows)[500.0] == pytest.approx(0.020000, abs=1e-9)
    assert db_rows(db, "select observation_count, invalid_count, duplicate_count from runs") == [(9, 0, 0)]
