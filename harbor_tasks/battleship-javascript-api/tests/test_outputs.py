import json
import os
import random
import re
import socket
import subprocess
import time
from pathlib import Path

import pytest
import requests

OUTPUT_DIR = Path("/app/output")
PACKAGE_JSON = OUTPUT_DIR / "package.json"
API_CLIENT_JS = OUTPUT_DIR / "battleship_api_client.js"
UI_JS = OUTPUT_DIR / "battleship_ui.js"
MAIN_JS = OUTPUT_DIR / "battleship_main.js"
SHOTS_JSON = Path("/app/shots.json")
FINAL_BOARD = Path("/app/final_board.txt")
API_SERVER = Path("/app/api_server.py")

BOARD_SIZE = 10
SHIP_LENGTHS = [5, 4, 3, 3, 2]
NUM_MATCHES = 40
MAX_AVG_MOVES = 70
MAX_MOVES_PER_GAME = 100
HIT = "X"
MISS = "."
UNKNOWN = "?"


def _get_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _wait_for_server(base_url: str, timeout_sec: float = 8.0) -> bool:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
            response = requests.post(f"{base_url}/game/init", json={"seed": 0}, timeout=0.5)
            if response.status_code == 200:
                return True
        except requests.RequestException:
            pass
        time.sleep(0.15)
    return False


def _install_node_dependencies() -> None:
    if not PACKAGE_JSON.exists():
        pytest.fail(f"Missing required file: {PACKAGE_JSON}")
    result = subprocess.run(
        ["npm", "install", "--silent"],
        cwd=str(OUTPUT_DIR),
        capture_output=True,
        text=True,
        timeout=240,
    )
    if result.returncode != 0:
        pytest.fail(
            "npm install failed.\n"
            f"STDOUT:\n{result.stdout}\n"
            f"STDERR:\n{result.stderr}"
        )


def _generate_fleet(seed: int) -> list[set[tuple[int, int]]]:
    rng = random.Random(seed)
    occupied: set[tuple[int, int]] = set()
    blocked: set[tuple[int, int]] = set()
    fleet: list[set[tuple[int, int]]] = []

    def in_bounds(row: int, col: int) -> bool:
        return 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE

    def neighbors(cell: tuple[int, int]) -> set[tuple[int, int]]:
        row, col = cell
        out: set[tuple[int, int]] = set()
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                nr = row + dr
                nc = col + dc
                if in_bounds(nr, nc):
                    out.add((nr, nc))
        return out

    for length in SHIP_LENGTHS:
        for _ in range(10_000):
            orientation = rng.choice(["horizontal", "vertical"])
            if orientation == "horizontal":
                row = rng.randrange(0, BOARD_SIZE)
                col = rng.randrange(0, BOARD_SIZE - length + 1)
                cells = {(row, col + i) for i in range(length)}
            else:
                row = rng.randrange(0, BOARD_SIZE - length + 1)
                col = rng.randrange(0, BOARD_SIZE)
                cells = {(row + i, col) for i in range(length)}
            if cells & occupied:
                continue
            if cells & blocked:
                continue
            occupied.update(cells)
            for cell in cells:
                blocked.update(neighbors(cell))
            fleet.append(cells)
            break
        else:
            pytest.fail("Unable to generate deterministic fleet for replay")
    return fleet


def _replay_match(seed: int, shots: list[list[int]]) -> tuple[bool, int, int]:
    fleet = _generate_fleet(seed)
    remaining = set().union(*fleet)
    seen: set[tuple[int, int]] = set()
    hits = 0

    for index, shot in enumerate(shots):
        if not isinstance(shot, list) or len(shot) != 2:
            pytest.fail(f"Shot {index} for seed {seed} must be [row, col]")
        row, col = shot
        if not isinstance(row, int) or not isinstance(col, int):
            pytest.fail(f"Shot {index} for seed {seed} must use integer coordinates")
        if not (0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE):
            pytest.fail(f"Shot {index} for seed {seed} out of bounds: ({row}, {col})")
        pos = (row, col)
        if pos in seen:
            pytest.fail(f"Duplicate shot for seed {seed}: ({row}, {col})")
        seen.add(pos)
        if pos in remaining:
            remaining.remove(pos)
            hits += 1
            if not remaining:
                return True, len(shots), hits

    return False, len(shots), hits


def _run_agent_with_server() -> dict:
    if SHOTS_JSON.exists():
        SHOTS_JSON.unlink()
    if FINAL_BOARD.exists():
        FINAL_BOARD.unlink()

    calls_log = Path(f"/tmp/battleship-api-calls-{int(time.time() * 1000)}.json")
    port = _get_free_port()
    base_url = f"http://127.0.0.1:{port}"

    server = subprocess.Popen(
        [
            "python3",
            str(API_SERVER),
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--calls-log",
            str(calls_log),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    if not _wait_for_server(base_url):
        server.terminate()
        stdout, stderr = server.communicate(timeout=2)
        pytest.fail(f"API server failed to start.\nSTDOUT:\n{stdout}\nSTDERR:\n{stderr}")

    try:
        env = os.environ.copy()
        env["BATTLESHIP_API_URL"] = base_url
        env["BATTLESHIP_DISABLE_TUI"] = "1"
        result = subprocess.run(
            ["node", str(MAIN_JS)],
            cwd=str(OUTPUT_DIR),
            env=env,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode != 0:
            pytest.fail(
                "Main script execution failed.\n"
                f"STDOUT:\n{result.stdout}\n"
                f"STDERR:\n{result.stderr}"
            )
    finally:
        server.terminate()
        try:
            stdout, stderr = server.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            server.kill()
            stdout, stderr = server.communicate(timeout=2)

    if not SHOTS_JSON.exists():
        pytest.fail("Missing output file /app/shots.json")
    if not FINAL_BOARD.exists():
        pytest.fail("Missing output file /app/final_board.txt")
    if not calls_log.exists():
        pytest.fail("Missing API call log from server; agent likely did not call API correctly")

    return {
        "calls_log": calls_log,
        "server_stdout": stdout,
        "server_stderr": stderr,
    }


# ------------------------------------------
# Static checks
# ------------------------------------------


def test_required_files_exist():
    """Verify all required Node.js files are present in /app/output."""
    for path in (PACKAGE_JSON, API_CLIENT_JS, UI_JS, MAIN_JS):
        if not path.exists():
            pytest.fail(f"Missing required file: {path}")


def test_package_json_contract():
    """Verify package.json has pinned dependencies and module contract."""
    try:
        data = json.loads(PACKAGE_JSON.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        pytest.fail(f"package.json is invalid JSON: {exc}")

    if data.get("type") != "module":
        pytest.fail('package.json must set "type": "module"')

    scripts = data.get("scripts", {})
    if "start" not in scripts or "battleship_main.js" not in str(scripts["start"]):
        pytest.fail('package.json must include scripts.start that runs battleship_main.js')

    deps = data.get("dependencies", {})
    for dep in ("ink", "react"):
        if dep not in deps:
            pytest.fail(f"package.json is missing required dependency: {dep}")
        version = str(deps[dep])
        if version.startswith("^") or version.startswith("~"):
            pytest.fail(f"Dependency {dep} must be pinned exactly, found {version}")


def test_ink_ui_usage():
    """Verify UI module uses Ink components for terminal rendering."""
    ui_source = UI_JS.read_text(encoding="utf-8")
    if not re.search(r"from\s+['\"]ink['\"]", ui_source):
        pytest.fail("battleship_ui.js must import from 'ink'")
    if "Box" not in ui_source or "Text" not in ui_source:
        pytest.fail("battleship_ui.js must use Ink Box and Text components")
    if "renderStatus" not in ui_source:
        pytest.fail("battleship_ui.js must export renderStatus")


def test_security_constraints():
    """Disallow common cheating and dynamic execution patterns."""
    combined = "\n".join(
        [
            API_CLIENT_JS.read_text(encoding="utf-8"),
            UI_JS.read_text(encoding="utf-8"),
            MAIN_JS.read_text(encoding="utf-8"),
        ]
    )
    forbidden_patterns = [
        r"\beval\s*\(",
        r"\bFunction\s*\(",
        r"child_process",
        r"/app/api_server\.py",
        r"environment/api_server\.py",
    ]
    for pattern in forbidden_patterns:
        if re.search(pattern, combined):
            pytest.fail(f"Forbidden pattern found in submission sources: {pattern}")


# ------------------------------------------
# Runtime checks
# ------------------------------------------


@pytest.fixture(scope="module")
def execution_result() -> dict:
    _install_node_dependencies()
    return _run_agent_with_server()


@pytest.fixture(scope="module")
def shots_data(execution_result: dict) -> dict:
    del execution_result
    try:
        return json.loads(SHOTS_JSON.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        pytest.fail(f"/app/shots.json is invalid JSON: {exc}")


def test_shots_schema(shots_data: dict):
    """Validate /app/shots.json shape and top-level metadata."""
    if not isinstance(shots_data, dict):
        pytest.fail("/app/shots.json root must be an object")

    matches = shots_data.get("matches")
    if not isinstance(matches, list):
        pytest.fail("shots.json must contain list key 'matches'")
    if len(matches) != NUM_MATCHES:
        pytest.fail(f"Expected {NUM_MATCHES} matches, got {len(matches)}")

    if shots_data.get("total_matches") != NUM_MATCHES:
        pytest.fail(f"total_matches must be {NUM_MATCHES}")

    if not isinstance(shots_data.get("average_moves"), (int, float)):
        pytest.fail("average_moves must be numeric")


def test_seed_coverage_and_match_fields(shots_data: dict):
    """Ensure seeds are exactly 0..39 and each match has required keys."""
    seeds = []
    for idx, match in enumerate(shots_data["matches"]):
        if not isinstance(match, dict):
            pytest.fail(f"Match {idx} must be an object")
        for key in ("seed", "gameId", "shots", "moves", "outcome"):
            if key not in match:
                pytest.fail(f"Match {idx} missing key '{key}'")
        seeds.append(match["seed"])
        if match["outcome"] != "won":
            pytest.fail(f"Match {idx} outcome must be 'won'")
        if not isinstance(match["moves"], int) or match["moves"] <= 0:
            pytest.fail(f"Match {idx} moves must be a positive integer")
        if match["moves"] != len(match["shots"]):
            pytest.fail(f"Match {idx} moves must equal len(shots)")

    if sorted(seeds) != list(range(NUM_MATCHES)):
        pytest.fail("Seeds in matches must exactly cover 0..39")


def test_replay_and_performance(shots_data: dict):
    """Replay all shot logs against deterministic boards and enforce move thresholds."""
    move_counts = []
    for match in shots_data["matches"]:
        seed = match["seed"]
        won, moves, hits = _replay_match(seed, match["shots"])
        if not won:
            pytest.fail(f"Replay failed for seed {seed}: shot sequence did not sink all ships")
        if hits != sum(SHIP_LENGTHS):
            pytest.fail(f"Replay for seed {seed} ended with invalid hit count: {hits}")
        if moves > MAX_MOVES_PER_GAME:
            pytest.fail(f"Seed {seed} exceeded hard move limit {MAX_MOVES_PER_GAME}: {moves}")
        move_counts.append(moves)

    computed_avg = sum(move_counts) / len(move_counts)
    reported_avg = float(shots_data["average_moves"])
    if abs(computed_avg - reported_avg) > 1e-6:
        pytest.fail(
            f"average_moves mismatch: reported {reported_avg}, computed {computed_avg}"
        )
    if computed_avg > MAX_AVG_MOVES:
        pytest.fail(f"Average moves {computed_avg:.2f} exceeds limit {MAX_AVG_MOVES}")


def test_final_board_format(execution_result: dict):
    """Validate final_board.txt format: 10x10 using X/. /? characters."""
    del execution_result
    lines = FINAL_BOARD.read_text(encoding="utf-8").splitlines()
    if len(lines) != BOARD_SIZE:
        pytest.fail(f"final_board.txt must have {BOARD_SIZE} lines, got {len(lines)}")
    allowed = {HIT, MISS, UNKNOWN}
    for idx, line in enumerate(lines):
        if len(line) != BOARD_SIZE:
            pytest.fail(f"Line {idx} must have {BOARD_SIZE} characters")
        for char in line:
            if char not in allowed:
                pytest.fail(f"Invalid board character '{char}' in final_board.txt")


def test_api_interaction_happened(execution_result: dict):
    """Verify gameplay required real API calls by inspecting server call metrics."""
    calls_log = execution_result["calls_log"]
    data = json.loads(Path(calls_log).read_text(encoding="utf-8"))

    if data.get("init_calls", 0) < NUM_MATCHES:
        pytest.fail("Expected at least one /game/init call per match")
    if data.get("place_calls", 0) < NUM_MATCHES:
        pytest.fail("Expected at least one /game/place-ships call per match")
    if data.get("attack_calls", 0) < NUM_MATCHES:
        pytest.fail("Expected attack calls but got too few")
    if data.get("status_calls", 0) < NUM_MATCHES:
        pytest.fail("Expected status polling calls but got too few")
