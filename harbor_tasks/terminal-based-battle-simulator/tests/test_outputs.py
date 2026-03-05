"""Pytest entrypoint for terminal-based-battle-simulator.

These tests intentionally map instruction requirements to concrete unit/E2E specs
implemented in Vitest and Playwright. Each pytest case executes one named JS spec
so behavior coverage is explicit and reviewable in this file.
"""

import subprocess
import os
import shutil
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest


def _tests_dir() -> Path:
    tests_dir = Path("/tests")
    if tests_dir.exists():
        return tests_dir
    return Path(__file__).resolve().parent


def _run_test_command(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=str(_tests_dir()),
        text=True,
        capture_output=True,
        check=False,
    )


def _assert_command_ok(command: list[str], requirement: str) -> None:
    result = _run_test_command(command)
    stdout_tail = result.stdout[-4000:] if result.stdout else ""
    stderr_tail = result.stderr[-4000:] if result.stderr else ""
    assert result.returncode == 0, (
        f"Requirement failed: {requirement}\n"
        f"Command failed: {' '.join(command)}\n"
        f"Exit code: {result.returncode}\n"
        f"--- stdout (tail) ---\n{stdout_tail}\n"
        f"--- stderr (tail) ---\n{stderr_tail}"
    )


def _start_server_with_env(port: int | None) -> subprocess.Popen[str]:
    server_path = Path("/app/server.js")
    if not server_path.exists():
        pytest.skip("Skipping server runtime checks: /app/server.js is unavailable in local workspace.")

    env = os.environ.copy()
    if port is None:
        env.pop("PORT", None)
    else:
        env["PORT"] = str(port)

    return subprocess.Popen(
        ["node", str(server_path)],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )


def _wait_until_http_ready(port: int, timeout_seconds: float = 15.0) -> None:
    deadline = time.time() + timeout_seconds
    url = f"http://127.0.0.1:{port}/"
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.0) as response:
                if response.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError):
            time.sleep(0.2)
    raise AssertionError(f"Server did not become ready at {url} within {timeout_seconds} seconds")


def _assert_server_uses_host_all_interfaces(port: int) -> None:
    if shutil.which("ss") is None:
        pytest.skip("Skipping host-binding check: 'ss' command is unavailable.")
    sockets = subprocess.run(
        ["ss", "-ltn"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert sockets.returncode == 0, f"Failed to inspect listening sockets:\n{sockets.stderr}"
    assert f"0.0.0.0:{port}" in sockets.stdout, (
        "Expected server to listen on 0.0.0.0 "
        f"for port {port}, got socket list:\n{sockets.stdout}"
    )


# E2E behavior coverage
def test_e2e_ui_contract() -> None:
    """Checks required data-testid UI elements are rendered."""
    _assert_command_ok(
        ["npm", "run", "test:e2e", "--", "--grep", "renders terminal battle simulator UI contract"],
        "required UI contract rendering",
    )


def test_e2e_ui_logic_loaded_from_battle_ui_js() -> None:
    """Checks that the browser loads UI logic from /battle-ui.js."""
    _assert_command_ok(
        ["npm", "run", "test:e2e", "--", "--grep", "ui logic is loaded from /battle-ui.js"],
        "ui logic script loading contract",
    )


def test_e2e_character_selection_updates_pre_battle_stats() -> None:
    """Checks selecting character updates HP/attack/defense before battle starts."""
    _assert_command_ok(
        ["npm", "run", "test:e2e", "--", "--grep", "character selection updates pre-battle stats"],
        "pre-battle character selection stat updates",
    )


def test_e2e_deterministic_battle_and_victory_points() -> None:
    """Checks deterministic battle progression and victory reward points."""
    _assert_command_ok(
        ["npm", "run", "test:e2e", "--", "--grep", "battle actions are deterministic and victory grants points"],
        "deterministic attack flow and victory points",
    )


def test_e2e_defend_guard_consumption() -> None:
    """Checks defend reduces one retaliation and guard is consumed afterward."""
    _assert_command_ok(
        ["npm", "run", "test:e2e", "--", "--grep", "defend reduces one retaliation and guard is consumed after use"],
        "defend action guard behavior",
    )


def test_e2e_defeat_terminal_state() -> None:
    """Checks defeat path sets terminal state and actions stop changing state."""
    _assert_command_ok(
        ["npm", "run", "test:e2e", "--", "--grep", "defeat sets terminal state and actions stop changing state"],
        "defeat condition and terminal state behavior",
    )


def test_e2e_victory_terminal_state() -> None:
    """Checks victory path sets terminal state and later actions do not mutate it."""
    _assert_command_ok(
        ["npm", "run", "test:e2e", "--", "--grep", "victory terminal state freezes further actions"],
        "victory condition and terminal state behavior",
    )


def test_e2e_start_battle_restarts_state() -> None:
    """Checks start-battle-btn restarts the battle to base HP and clears result."""
    _assert_command_ok(
        ["npm", "run", "test:e2e", "--", "--grep", "start-battle restarts battle state to base values"],
        "start battle restart behavior",
    )


def test_e2e_upgrade_noop_without_points() -> None:
    """Checks upgrade button does nothing when upgrade points are zero."""
    _assert_command_ok(
        ["npm", "run", "test:e2e", "--", "--grep", "upgrade button does nothing when upgrade points are zero"],
        "upgrade no-op at zero points",
    )


def test_e2e_upgrade_and_summary_persistence() -> None:
    """Checks attack upgrade effects and /api/summary file persistence contract."""
    _assert_command_ok(
        ["npm", "run", "test:e2e", "--", "--grep", "attack upgrade applies and summary file is persisted"],
        "upgrade behavior and summary persistence",
    )


def test_e2e_summary_response_includes_ok_true() -> None:
    """Checks POST /api/summary returns JSON containing ok=true."""
    _assert_command_ok(
        ["npm", "run", "test:e2e", "--", "--grep", "save summary response includes ok true"],
        "summary API response contract",
    )


def test_server_uses_default_port_3000_when_port_unset() -> None:
    """Checks server starts on default port 3000 and serves root when PORT is unset."""
    server = _start_server_with_env(port=None)
    try:
        _wait_until_http_ready(port=3000)
        _assert_server_uses_host_all_interfaces(port=3000)
    finally:
        server.terminate()
        server.wait(timeout=5)


def test_server_respects_port_environment_variable() -> None:
    """Checks server uses PORT env var and serves root on that port."""
    server = _start_server_with_env(port=3456)
    try:
        _wait_until_http_ready(port=3456)
        _assert_server_uses_host_all_interfaces(port=3456)
    finally:
        server.terminate()
        server.wait(timeout=5)
