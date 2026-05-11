"""Tests for milestone 4: Solution in UI."""

import json
import os
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from conftest import API_BASE, SERVER_JS, UI_BASE


DEFAULT_SOLUTION_ROWS = [
    "REVENGE",
    " HIS FO",
    "UL AND ",
    "MOST UN",
    "NATURAL",
    " MURDER",
]


def _tests_dir() -> Path:
    return Path("/tests")


def _run_e2e(grep: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["npm", "run", "test:e2e", "--", "--grep", grep],
        cwd=str(_tests_dir()),
        text=True,
        capture_output=True,
        check=False,
    )


def _fetch_json(url: str, timeout: int = 5) -> dict:
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def _assert_rows_match_board(rows: list[str], board: dict) -> None:
    for i, (row, pat) in enumerate(zip(rows, board["row_patterns"])):
        assert re.fullmatch(pat, row), (
            f"Row {i+1} from /api/solve does not match pattern: {pat}"
        )

    for j, pat in enumerate(board["col_patterns"]):
        col = "".join(row[j] for row in rows)
        assert re.fullmatch(pat, col), (
            f"Column {j+1} from /api/solve does not match pattern: {pat}"
        )


def _wait_for_root(port: int, max_attempts: int = 30, delay: float = 0.2) -> bool:
    for _ in range(max_attempts):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1) as resp:
                if resp.status == 200:
                    return True
        except (urllib.error.URLError, OSError, TimeoutError):
            pass
        time.sleep(delay)
    return False


class TestMilestone4:
    """Milestone 4: /api/solve and Solve button behavior."""

    def test_api_solve_endpoint_reachable(self, start_node_server):
        """Verify GET /api/solve returns row strings that satisfy the current board regexes."""
        _ = start_node_server
        data = _fetch_json(f"{UI_BASE}/api/solve", timeout=30)
        rows = data.get("rows")
        assert isinstance(rows, list), "/api/solve must return a 'rows' list"
        assert len(rows) == 6, f"/api/solve must return exactly 6 rows, got {len(rows)}"
        assert all(isinstance(r, str) and len(r) == 7 for r in rows), (
            "Each row from /api/solve must be a 7-character string"
        )
        _assert_rows_match_board(rows, _fetch_json(f"{API_BASE}/api/board"))

    def test_api_solve_invokes_python_solver(self, start_clues_api):
        """Verify GET /api/solve is derived by invoking python3 /app/solver.py."""
        _ = start_clues_api
        port = 3017
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            marker_path = tmp_path / "solver-called.txt"
            fake_python = tmp_path / "python3"
            fake_python.write_text(
                "#!/usr/bin/env bash\n"
                f"printf '%s\\n' \"$@\" > {marker_path}\n"
                "cat <<'JSON'\n"
                f"{json.dumps({'rows': DEFAULT_SOLUTION_ROWS})}\n"
                "JSON\n",
                encoding="utf-8",
            )
            fake_python.chmod(0o755)

            env = os.environ.copy()
            env["PORT"] = str(port)
            env["API_BASE_URL"] = API_BASE
            env["PATH"] = f"{tmp_path}{os.pathsep}{env['PATH']}"

            proc = subprocess.Popen(
                ["node", str(SERVER_JS)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                cwd="/app",
                env=env,
            )
            try:
                if not _wait_for_root(port):
                    if proc.poll() is None:
                        proc.terminate()
                        proc.wait(timeout=5)
                    stderr = proc.stderr.read() if proc.stderr else ""
                    raise AssertionError(f"Node server failed to start. stderr: {stderr}")
                data = _fetch_json(f"http://127.0.0.1:{port}/api/solve", timeout=10)
                assert data.get("rows") == DEFAULT_SOLUTION_ROWS
                assert marker_path.exists(), "server.js did not invoke python3"
                assert marker_path.read_text(encoding="utf-8").strip() == "/app/solver.py"
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()

    def test_e2e_solution_in_ui(self, start_node_server):
        """Verify Solve button populates the grid with the correct letters and hyphens for spaces."""
        _ = start_node_server
        result = _run_e2e("solve button populates grid with correct solution")
        assert result.returncode == 0, (
            f"E2E solution test failed. stdout: {result.stdout} stderr: {result.stderr}"
        )
