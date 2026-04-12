"""Tests for milestone 2: Node CLI."""

import json
from pathlib import Path

import httpx

from conftest import API_BASE, CLI_FILE, _run_cli


class TestMilestone2:
    """Milestone 2: game-cli.js subcommands."""

    def test_cli_file_exists(self) -> None:
        """CLI entrypoint exists at /app/game-cli.js."""
        assert CLI_FILE.exists(), f"Expected CLI at {CLI_FILE}"

    def test_create_game_writes_session(self, server) -> None:
        """create-game prints JSON and writes /app/output/session.json with gameId."""
        sf = Path("/app/output/session.json")
        if sf.exists():
            sf.unlink()
        proc = _run_cli(["create-game", "--seed", "55"])
        assert proc.returncode == 0, proc.stderr
        out = json.loads(proc.stdout)
        assert "gameId" in out
        assert sf.exists()
        session = json.loads(sf.read_text())
        assert session.get("gameId") == out.get("gameId")
        assert session.get("seed") == 55

    def test_guess_and_status(self, server) -> None:
        """guess and status subcommands return API JSON on stdout."""
        secret = __import__("random").Random(88).choices(range(6), k=4)
        cr = httpx.post(f"{API_BASE}/games", json={"seed": 88}, timeout=4.0)
        gid = cr.json()["gameId"]
        gproc = _run_cli(
            ["guess", "--gameId", gid, "--guess", json.dumps(secret)]
        )
        assert gproc.returncode == 0, gproc.stderr
        gdata = json.loads(gproc.stdout)
        assert gdata.get("exact") == 4
        sproc = _run_cli(["status", "--gameId", gid])
        assert sproc.returncode == 0, sproc.stderr
        sdata = json.loads(sproc.stdout)
        assert sdata.get("gameId") == gid
        assert sdata.get("state") == "won"

    def test_run_demo_writes_summary(self, server) -> None:
        """run-demo exits 0 and writes game_summary.json with gameId, won, guesses."""
        gf = Path("/app/output/game_summary.json")
        if gf.exists():
            gf.unlink()
        proc = _run_cli(["run-demo", "--seed", "42"])
        assert proc.returncode == 0, proc.stderr
        assert gf.exists()
        summary = json.loads(gf.read_text())
        assert "gameId" in summary
        assert "won" in summary
        assert "guesses" in summary
        assert isinstance(summary["guesses"], list)
        assert len(summary["guesses"]) >= 1
