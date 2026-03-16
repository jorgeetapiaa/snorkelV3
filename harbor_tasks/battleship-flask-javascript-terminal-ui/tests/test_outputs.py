"""Tests for Battleship Flask API and JavaScript terminal CLI task."""

import json
import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

API_BASE = "http://127.0.0.1:5000"
SERVER_FILE = Path("/app/server.py")
CLI_FILE = Path("/app/game-cli.js")
TUI_FILE = Path("/app/game-tui.js")


def _engine_path() -> Path:
    p1 = Path("/app/game_engine.py")
    p2 = Path("/app/src/game_engine.py")
    return p1 if p1.exists() else p2


def _wait_for_server(base_url: str, timeout_sec: float = 8.0) -> bool:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
            r = httpx.get(f"{base_url}/health", timeout=1.0)
            if r.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(0.2)
    return False


@pytest.fixture(scope="module", autouse=True)
def server():
    """Start the Flask server for all tests."""
    if not SERVER_FILE.exists():
        pytest.fail(f"Expected server file not found: {SERVER_FILE}")
    if not CLI_FILE.exists():
        pytest.fail(f"Expected CLI file not found: {CLI_FILE}")
    env = os.environ.copy()
    env["PORT"] = "5000"
    proc = subprocess.Popen(
        [sys.executable, str(SERVER_FILE)],
        cwd="/app",
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    if not _wait_for_server(API_BASE):
        stderr = proc.stderr.read() if proc.stderr else ""
        try:
            proc.terminate()
            proc.wait(timeout=3)
        except Exception:
            pass
        pytest.fail(f"Server did not become ready on {API_BASE}. stderr: {stderr}")
    yield proc
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def _register_player(base_url: str, name: str) -> str:
    response = httpx.post(f"{base_url}/register", json={"name": name}, timeout=4.0)
    assert response.status_code == 201, f"POST /register must return 201, got {response.status_code}: {response.text}"
    payload = response.json()
    assert "playerId" in payload
    assert payload.get("name") == name
    return payload["playerId"]


def _fleet_p1() -> list[dict]:
    return [
        {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
        {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
        {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
        {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
        {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
    ]


def _fleet_p2() -> list[dict]:
    return [
        {"row": 0, "col": 6, "length": 5, "orientation": "vertical"},
        {"row": 1, "col": 8, "length": 4, "orientation": "vertical"},
        {"row": 6, "col": 6, "length": 3, "orientation": "vertical"},
        {"row": 6, "col": 8, "length": 3, "orientation": "vertical"},
        {"row": 8, "col": 1, "length": 2, "orientation": "horizontal"},
    ]


def _run_cli(args: list[str], env: dict | None = None) -> subprocess.CompletedProcess:
    merged = os.environ.copy()
    if env:
        merged.update(env)
    return subprocess.run(
        ["node", str(CLI_FILE), *args],
        cwd="/app",
        env=merged,
        text=True,
        capture_output=True,
        timeout=60,
    )


def test_game_engine_file_exists():
    """Game engine file exists at required location."""
    assert _engine_path().exists(), "Expected /app/game_engine.py or /app/src/game_engine.py"


def test_game_engine_exports_and_smoke_flow():
    """Engine exports create_game/place_ships/fire_shot and runs a basic flow."""
    assert _engine_path().exists()
    sys.path.insert(0, "/app")
    try:
        from game_engine import create_game, place_ships, fire_shot
    except ImportError:
        sys.path.insert(0, "/app/src")
        from game_engine import create_game, place_ships, fire_shot
    g = create_game()
    game_id = g.get("id") or g.get("gameId")
    assert game_id
    p1 = _fleet_p1()
    p2 = _fleet_p2()
    place_ships(game_id, "p1", p1)
    place_ships(game_id, "p2", p2)
    shot = fire_shot(game_id, 0, 0)
    assert shot and isinstance(shot, dict)
    assert shot.get("result") in ("hit", "miss", "sink")
    assert "game_over" in shot and "winner" in shot
    assert isinstance(shot["game_over"], bool)


def test_engine_accepts_arbitrary_player_ids():
    """Engine accepts arbitrary string player IDs."""
    assert _engine_path().exists()
    sys.path.insert(0, "/app")
    try:
        from game_engine import create_game, place_ships, fire_shot
    except ImportError:
        sys.path.insert(0, "/app/src")
        from game_engine import create_game, place_ships, fire_shot
    g = create_game()
    game_id = g.get("id") or g.get("gameId")
    place_ships(game_id, "alice", _fleet_p1())
    place_ships(game_id, "bob", _fleet_p2())
    shot = fire_shot(game_id, 0, 0)
    assert shot and shot.get("result") in ("hit", "miss", "sink")


def test_data_directory_and_db_exist(server):
    """Database is persisted at /app/data/games.db."""
    assert Path("/app/data").exists() and Path("/app/data").is_dir()
    assert Path("/app/data/games.db").exists()


def test_required_tables_and_snake_case_columns(server):
    """Required tables exist and use snake_case column names."""
    conn = sqlite3.connect("/app/data/games.db")
    try:
        tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        for required in ("players", "games", "shots", "scores"):
            assert required in tables
        players_cols = {row[1] for row in conn.execute("PRAGMA table_info(players)").fetchall()}
        games_cols = {row[1] for row in conn.execute("PRAGMA table_info(games)").fetchall()}
        shots_cols = {row[1] for row in conn.execute("PRAGMA table_info(shots)").fetchall()}
        scores_cols = {row[1] for row in conn.execute("PRAGMA table_info(scores)").fetchall()}
        assert {"id", "name"}.issubset(players_cols)
        assert {"id", "player1_id", "player2_id", "state"}.issubset(games_cols)
        assert {"game_id", "shooter_id", "row", "col", "result"}.issubset(shots_cols)
        assert {"player_id", "wins", "total_games"}.issubset(scores_cols)
        assert "playerId" not in players_cols | games_cols | shots_cols | scores_cols
    finally:
        conn.close()


def test_uses_python_sqlite():
    """Application uses Python sqlite3 for persistence."""
    for path in [Path("/app/db.py"), Path("/app/server.py")]:
        if path.exists():
            assert "sqlite3" in path.read_text(encoding="utf-8", errors="ignore")
            return
    pytest.fail("No db.py or server.py found")


def test_flask_dependency():
    """server.py uses Flask."""
    assert SERVER_FILE.exists()
    assert "flask" in SERVER_FILE.read_text(encoding="utf-8", errors="ignore").lower()


def test_engine_rejects_ships_touching_diagonally(server):
    """Engine rejects ship placements that touch another ship diagonally."""
    sys.path.insert(0, "/app")
    try:
        from game_engine import create_game, place_ships
    except ImportError:
        sys.path.insert(0, "/app/src")
        from game_engine import create_game, place_ships
    g = create_game()
    game_id = g.get("id") or g.get("gameId")
    # Ship at (0,0)-(0,4) horizontal; ship at (1,1)-(1,4) touches diagonally at (0,0)-(1,1)
    touching_fleet = [
        {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
        {"row": 1, "col": 1, "length": 4, "orientation": "horizontal"},
        {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
        {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
        {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
    ]
    caught = False
    try:
        place_ships(game_id, "p1", touching_fleet)
    except (ValueError, Exception):
        caught = True
    assert caught, "Engine must reject ships that touch diagonally"


def test_engine_rejects_invalid_placements(server):
    """Engine rejects invalid placements, pre-ready shots, and duplicate shots."""
    sys.path.insert(0, "/app")
    try:
        from game_engine import create_game, place_ships, fire_shot
    except ImportError:
        sys.path.insert(0, "/app/src")
        from game_engine import create_game, place_ships, fire_shot
    g = create_game()
    game_id = g.get("id") or g.get("gameId")
    valid = _fleet_p1()
    bad_state = False
    try:
        fire_shot(game_id, 0, 0)
    except (ValueError, Exception):
        bad_state = True
    assert bad_state
    overlap = False
    try:
        place_ships(game_id, "p1", [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 0, "col": 0, "length": 4, "orientation": "horizontal"},
            *_fleet_p1()[2:],
        ])
    except (ValueError, Exception):
        overlap = True
    assert overlap
    g2 = create_game()
    game_id2 = g2.get("id") or g2.get("gameId")
    place_ships(game_id2, "p1", valid)
    place_ships(game_id2, "p2", _fleet_p2())
    fire_shot(game_id2, 0, 0)
    fire_shot(game_id2, 9, 9)
    dup = False
    try:
        fire_shot(game_id2, 0, 0)
    except (ValueError, Exception):
        dup = True
    assert dup


def test_engine_enforces_fleet_lengths(server):
    """Engine rejects incorrect fleet lengths and order."""
    sys.path.insert(0, "/app")
    try:
        from game_engine import create_game, place_ships
    except ImportError:
        sys.path.insert(0, "/app/src")
        from game_engine import create_game, place_ships
    for bad_fleet in [
        [_fleet_p1()[0], _fleet_p1()[1], _fleet_p1()[2], _fleet_p1()[3], {"row": 8, "col": 0, "length": 4, "orientation": "horizontal"}],
        [{"row": 0, "col": 0, "length": 4, "orientation": "horizontal"}, {"row": 2, "col": 0, "length": 5, "orientation": "horizontal"}, *_fleet_p1()[2:]],
    ]:
        g = create_game()
        game_id = g.get("id") or g.get("gameId")
        caught = False
        try:
            place_ships(game_id, "p1", bad_fleet)
        except (ValueError, Exception):
            caught = True
        assert caught


def test_engine_10x10_bounds(server):
    """Engine accepts 0..9 and rejects row/col 10."""
    sys.path.insert(0, "/app")
    try:
        from game_engine import create_game, place_ships, fire_shot
    except ImportError:
        sys.path.insert(0, "/app/src")
        from game_engine import create_game, place_ships, fire_shot
    g = create_game()
    game_id = g.get("id") or g.get("gameId")
    place_ships(game_id, "p1", _fleet_p1())
    place_ships(game_id, "p2", [
        {"row": 0, "col": 5, "length": 5, "orientation": "vertical"},
        {"row": 1, "col": 7, "length": 4, "orientation": "vertical"},
        {"row": 6, "col": 5, "length": 3, "orientation": "vertical"},
        {"row": 6, "col": 7, "length": 3, "orientation": "vertical"},
        {"row": 9, "col": 0, "length": 2, "orientation": "horizontal"},
    ])
    assert fire_shot(game_id, 0, 9).get("result") in ("hit", "miss", "sink")
    caught = False
    try:
        fire_shot(game_id, 10, 0)
    except (ValueError, Exception):
        caught = True
    assert caught


def test_full_api_flow_with_scores_and_history(server):
    """Register, create/join, place, shoot, verify scores/history."""
    p1_id = _register_player(API_BASE, "Player-A")
    p2_id = _register_player(API_BASE, "Player-B")
    game = httpx.post(f"{API_BASE}/games", json={"playerId": p1_id}, timeout=4.0)
    assert game.status_code == 201
    game_id = game.json()["gameId"]
    join = httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2_id}, timeout=4.0)
    assert join.status_code == 200
    assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p2_id, "row": 0, "col": 0}, timeout=4.0).status_code == 400
    assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1_id, "ships": _fleet_p1()}, timeout=4.0).status_code == 200
    assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p2_id, "ships": _fleet_p2()}, timeout=4.0).status_code == 200
    p2_cells = [(0, 6), (1, 6), (2, 6), (3, 6), (4, 6), (1, 8), (2, 8), (3, 8), (4, 8), (6, 6), (7, 6), (8, 6), (6, 8), (7, 8), (8, 8), (8, 1), (8, 2)]
    p2_miss = [(9, 9), (9, 8), (9, 7), (9, 6), (9, 5), (9, 4), (9, 3), (9, 2), (9, 1), (7, 9), (6, 9), (5, 9), (4, 9), (3, 9), (2, 9), (1, 9), (0, 9)]
    p1_won = False
    for idx, (row, col) in enumerate(p2_cells):
        shot = httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1_id, "row": row, "col": col}, timeout=4.0)
        assert shot.status_code == 200
        data = shot.json()
        assert data.get("result") in ("hit", "miss", "sink")
        assert "gameOver" in data and "winner" in data
        if data.get("gameOver"):
            assert data.get("winner") is not None, "winner must be set when gameOver is true"
            p1_won = data.get("winner") == p1_id
            break
        assert data.get("winner") is None, "winner must be null when gameOver is false"
        mr, mc = p2_miss[idx]
        p2_res = httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p2_id, "row": mr, "col": mc}, timeout=4.0)
        assert p2_res.status_code == 200
        p2_data = p2_res.json()
        if not p2_data.get("gameOver"):
            assert p2_data.get("winner") is None, "winner must be null when gameOver is false"
    assert p1_won
    history = httpx.get(f"{API_BASE}/games/{game_id}/history", timeout=4.0)
    assert history.status_code == 200
    hist = history.json().get("history", [])
    assert len(hist) >= 1
    assert all(k in hist[0] for k in ("shooterId", "row", "col", "result"))
    scores = httpx.get(f"{API_BASE}/scores", timeout=4.0)
    assert scores.status_code == 200
    by_id = {r["playerId"]: r for r in scores.json().get("scores", []) if "playerId" in r}
    assert p1_id in by_id and p2_id in by_id
    assert by_id[p1_id]["wins"] >= 1
    assert by_id[p1_id]["totalGames"] >= 1, "Winner must have totalGames incremented"
    assert by_id[p2_id]["totalGames"] >= 1, "Loser must have totalGames incremented"


def test_cli_register_and_create_game(server):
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


def test_cli_place_and_fire(server):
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


def test_cli_status_and_join_game(server):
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


def test_get_games_returns_player1id_player2id(server):
    """GET /games/:gameId returns player1Id and player2Id fields."""
    p1 = _register_player(API_BASE, "GetGames-A")
    p2 = _register_player(API_BASE, "GetGames-B")
    game_id = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
    httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
    r = httpx.get(f"{API_BASE}/games/{game_id}", timeout=4.0)
    assert r.status_code == 200
    data = r.json()
    assert "player1Id" in data, "GET /games must include player1Id"
    assert "player2Id" in data, "GET /games must include player2Id"
    assert data["player1Id"] == p1
    assert data["player2Id"] == p2


def test_run_demo_completes_game(server):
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


def _run_tui_demo(env: dict | None = None) -> subprocess.CompletedProcess:
    """Run game-tui.js --demo and return the result."""
    merged = os.environ.copy()
    if env:
        merged.update(env)
    return subprocess.run(
        ["node", str(TUI_FILE), "--demo"],
        cwd="/app",
        env=merged,
        text=True,
        capture_output=True,
        timeout=90,
    )


def test_tui_file_exists():
    """TUI file exists at /app/game-tui.js."""
    assert TUI_FILE.exists(), f"Expected TUI file at {TUI_FILE}"


def test_tui_demo_mode_runs(server):
    """TUI --demo mode runs and exits with code 0."""
    proc = _run_tui_demo()
    assert proc.returncode == 0, (
        f"TUI --demo must exit 0. stderr: {proc.stderr!r}"
    )


def test_tui_demo_produces_board_output(server):
    """TUI --demo outputs 10x10 grid with visual feedback (symbols) for hit/miss/sink."""
    proc = _run_tui_demo()
    assert proc.returncode == 0, f"TUI --demo failed: {proc.stderr!r}"
    stdout = proc.stdout or ""
    lines = [ln.strip() for ln in stdout.splitlines() if ln.strip()]
    assert len(lines) >= 10, "TUI must output at least 10 lines for 10x10 grid"
    has_symbols = any(
        s in stdout for s in ("X", "O", ".", "hit", "miss", "sink")
    )
    assert has_symbols, (
        "TUI must show visual feedback for hit/miss/sink (e.g., X, O, ., or hit/miss/sink)"
    )


def test_tui_honors_api_base_url():
    """TUI honors API_BASE_URL environment variable."""
    env = {"PORT": "5003", **os.environ}
    proc = subprocess.Popen(
        [sys.executable, str(SERVER_FILE)],
        cwd="/app",
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        assert _wait_for_server("http://127.0.0.1:5003")
        tui = _run_tui_demo(env={"API_BASE_URL": "http://127.0.0.1:5003"})
        assert tui.returncode == 0, f"TUI with API_BASE_URL override failed: {tui.stderr!r}"
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except Exception:
            proc.kill()


def test_cli_honors_api_base_url():
    """CLI honors API_BASE_URL environment variable."""
    env = {"PORT": "5001", **os.environ}
    proc = subprocess.Popen(
        [sys.executable, str(SERVER_FILE)],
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


def test_api_responses_are_json(server):
    """All API responses return JSON with Content-Type application/json."""
    p1 = _register_player(API_BASE, "JsonCheck-A")
    game_id = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
    endpoints = [
        (httpx.get, "/health", {}),
        (httpx.get, f"/games/{game_id}", {}),
        (httpx.get, "/scores", {}),
    ]
    for method, path, kwargs in endpoints:
        r = method(f"{API_BASE}{path}", timeout=4.0, **kwargs)
        assert "application/json" in r.headers.get("content-type", "").lower(), (
            f"{method.__name__} {path} must return Content-Type application/json"
        )
        r.json()


def test_json_404_responses(server):
    """Unknown game endpoints return JSON 404."""
    for method, path, kwargs in [
        (httpx.get, "/games/does-not-exist", {}),
        (httpx.get, "/games/does-not-exist/history", {}),
        (httpx.post, "/games/does-not-exist/join", {"json": {"playerId": "missing"}}),
    ]:
        r = method(f"{API_BASE}{path}", timeout=4.0, **kwargs)
        assert r.status_code == 404
        assert "application/json" in r.headers.get("content-type", "").lower()


def test_join_full_game_returns_400_or_404(server):
    """Joining a full game returns 400 or 404."""
    p1, p2, p3 = _register_player(API_BASE, "A"), _register_player(API_BASE, "B"), _register_player(API_BASE, "C")
    game_id = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
    assert httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0).status_code == 200
    assert httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p3}, timeout=4.0).status_code in (400, 404)


def test_duplicate_shot_returns_400(server):
    """Shooting the same cell again returns 400; turn does not advance."""
    p1 = _register_player(API_BASE, "Dup-A")
    p2 = _register_player(API_BASE, "Dup-B")
    game_id = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
    httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
    httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1, "ships": _fleet_p1()}, timeout=4.0)
    httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p2, "ships": _fleet_p2()}, timeout=4.0)
    assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1, "row": 0, "col": 6}, timeout=4.0).status_code == 200
    assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p2, "row": 9, "col": 9}, timeout=4.0).status_code == 200
    assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1, "row": 1, "col": 6}, timeout=4.0).status_code == 200
    assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p2, "row": 9, "col": 9}, timeout=4.0).status_code == 400
    assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p2, "row": 9, "col": 8}, timeout=4.0).status_code == 200


def test_db_initialized_before_any_api_request():
    """DB and tables exist on server startup before first HTTP call."""
    port = 5102
    proc = subprocess.Popen(
        [sys.executable, str(SERVER_FILE)],
        cwd="/app",
        env={"PORT": str(port), **os.environ},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        deadline = time.time() + 6.0
        while time.time() < deadline:
            if os.path.exists("/app/data/games.db"):
                conn = sqlite3.connect("file:/app/data/games.db?mode=ro", uri=True)
                tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
                conn.close()
                if {"players", "games", "shots", "scores"}.issubset(tables):
                    return
            time.sleep(0.2)
        pytest.fail("DB not initialized on startup")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except Exception:
            pass


def test_python_dependencies_pinned():
    """Python dependencies use exact versions (no ^ or ~)."""
    dockerfile = Path(__file__).resolve().parent.parent / "environment" / "Dockerfile"
    if dockerfile.exists():
        content = dockerfile.read_text()
        for line in content.splitlines():
            if "pip install" in line.lower() or "pip install" in line:
                assert "==" in line or "pip install" in line, (
                    "pip install must use == for exact versions"
                )
                assert "~" not in line and "^" not in line, (
                    "Python dependencies must be pinned (no ^ or ~)"
                )
    req_file = Path("/app/requirements.txt")
    if req_file.exists():
        for line in req_file.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                assert "~" not in line and "^" not in line, (
                    "requirements.txt must use exact versions (no ^ or ~)"
                )


def test_npm_dependencies_pinned():
    """npm dependencies use exact versions (no ^ or ~)."""
    pkg = Path("/app/package.json")
    if not pkg.exists():
        pytest.skip("No package.json in /app")
    data = json.loads(pkg.read_text())
    deps = data.get("dependencies", {})
    for name, ver in deps.items():
        assert "~" not in str(ver) and "^" not in str(ver), (
            f"npm dependency {name} must be pinned (no ^ or ~): got {ver}"
        )


def test_server_respects_port_override():
    """Server starts on overridden PORT."""
    proc = subprocess.Popen(
        [sys.executable, str(SERVER_FILE)],
        cwd="/app",
        env={"PORT": "5123", **os.environ},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        assert _wait_for_server("http://localhost:5123")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except Exception:
            proc.kill()
