"""Tests for milestone 2. Run alone with: pytest tests/test_m2.py"""

import json
import os
import subprocess
from pathlib import Path

import httpx
import pytest

from conftest import (
    API_BASE,
    CLI_FILE,
    SERVER_FILE,
    _engine_path,
    _fleet_p1,
    _fleet_p2,
    _register_player,
    _run_cli,
    _wait_for_server,
)


@pytest.fixture(autouse=True, scope="module")
def _require_milestone1():
    """Milestone 2 requires milestone 1 artifacts (game engine + server)."""
    assert _engine_path().exists(), (
        "Milestone 1 prerequisite: game engine file must exist at "
        "/app/game_engine.js or /app/src/game_engine.js"
    )
    assert SERVER_FILE.exists(), (
        "Milestone 1 prerequisite: server file must exist at /app/server.js"
    )


class TestMilestone2:
    """Milestone 2: Node CLI."""

    def test_cli_file_exists(self) -> None:
        """CLI file exists at /app/game-cli.js."""
        assert CLI_FILE.exists(), f"Expected CLI file at {CLI_FILE}"

    def test_cli_register_and_create_game(self, server) -> None:
        """CLI register and create-game create session.json."""
        sf = Path("/app/output/session.json")
        if sf.exists():
            sf.unlink()
        assert _run_cli(["register", "--name", "CliTester"]).returncode == 0
        assert sf.exists()
        session = json.loads(sf.read_text())
        assert "playerId" in session
        assert _run_cli(["create-game", "--playerId", session["playerId"]]).returncode == 0
        session = json.loads(sf.read_text())
        assert "gameId" in session

    def test_cli_place_and_fire(self, server) -> None:
        """CLI place and fire commands work via API."""
        p1 = _register_player(API_BASE, "PlaceFire-A")
        p2 = _register_player(API_BASE, "PlaceFire-B")
        game_id = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        assert _run_cli(["place", "--gameId", game_id, "--playerId", p1, "--ships", json.dumps(_fleet_p1())]).returncode == 0
        assert _run_cli(["place", "--gameId", game_id, "--playerId", p2, "--ships", json.dumps(_fleet_p2())]).returncode == 0
        fire = _run_cli(["fire", "--gameId", game_id, "--playerId", p1, "--row", "0", "--col", "6"])
        assert fire.returncode == 0
        fire_data = json.loads(fire.stdout)
        assert fire_data.get("result") in ("hit", "miss", "sink")
        if not fire_data.get("gameOver"):
            assert fire_data.get("winner") is None, "winner must be null when gameOver is false"

    def test_cli_status_and_join_game(self, server) -> None:
        """CLI status and join-game commands work via API."""
        p1 = _register_player(API_BASE, "StatusJoin-A")
        p2 = _register_player(API_BASE, "StatusJoin-B")
        game_id = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        join = _run_cli(["join-game", "--gameId", game_id, "--playerId", p2])
        assert join.returncode == 0, join.stderr
        status = _run_cli(["status", "--gameId", game_id])
        assert status.returncode == 0, status.stderr
        data = json.loads(status.stdout)
        assert data.get("gameId") == game_id
        assert data.get("status") in ("waiting", "active", "finished")

    def test_run_demo_completes_game(self, server) -> None:
        """CLI run-demo performs automated two-player game and writes game_summary.json."""
        sf = Path("/app/output/game_summary.json")
        if sf.exists():
            sf.unlink()
        proc = _run_cli(["run-demo", "--name", "Runner"])
        assert proc.returncode == 0, proc.stderr
        assert sf.exists()
        summary = json.loads(sf.read_text())
        assert "gameId" in summary and "winner" in summary and "shots" in summary
        assert isinstance(summary["shots"], list)
        assert summary["winner"] is not None

    def test_cli_honors_api_base_url(self) -> None:
        """CLI honors API_BASE_URL environment variable."""
        env = {"PORT": "5001", **os.environ}
        proc = subprocess.Popen(
            ["node", str(SERVER_FILE)],
            cwd="/app",
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            assert _wait_for_server("http://127.0.0.1:5001")
            cli = _run_cli(["register", "--name", "AltUser"], env={"API_BASE_URL": "http://127.0.0.1:5001"})
            assert cli.returncode == 0
            assert "playerId" in json.loads(Path("/app/output/session.json").read_text())
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except Exception:
                proc.kill()

    def test_npm_dependencies_pinned(self) -> None:
        """npm dependencies use exact versions (no ^ or ~)."""
        import pytest

        pkg = Path("/app/package.json")
        if not pkg.exists():
            pytest.skip("No package.json in /app")
        data = json.loads(pkg.read_text())
        deps = data.get("dependencies", {})
        for name, ver in deps.items():
            assert "~" not in str(ver) and "^" not in str(ver), (
                f"npm dependency {name} must be pinned (no ^ or ~): got {ver}"
            )
