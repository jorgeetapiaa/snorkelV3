import os
import sys
import json
import subprocess
import importlib.util
import pytest

# ==========================================
# Configuration
# ==========================================

AGENT_PATH = "/app/output/battleship_shot_agent.py"
MAIN_SCRIPT_PATH = "/app/output/battleship_shot_main.py"
OUTPUT_JSON_PATH = "/app/shots.json"
OPPONENT_PATH = "/app/opponent.py"

# Constraints
MAX_AGENT_FILE_SIZE_KB = 30
MAX_MAIN_FILE_SIZE_KB = 10
MAX_AVG_MOVES = 35
MAX_MOVES_PER_GAME = 150
NUM_MATCHES = 25

# Allowed imports for agent
ALLOWED_IMPORTS = {
    "numpy",
    "math",
    "random",
    "collections",
    "time",
    "__future__",
    "itertools",
    "subprocess",
    "json",
    "sys",
}

# ==========================================
# Static Constraints Tests
# ==========================================

def test_agent_file_exists():
    """Verify agent file exists."""
    if not os.path.exists(AGENT_PATH):
        pytest.fail(f"Agent file missing: {AGENT_PATH}")


def test_main_script_exists():
    """Verify main script file exists."""
    if not os.path.exists(MAIN_SCRIPT_PATH):
        pytest.fail(f"Main script file missing: {MAIN_SCRIPT_PATH}")


def test_file_sizes():
    """Verify file sizes are within limits."""
    agent_size_kb = os.path.getsize(AGENT_PATH) / 1024.0
    main_size_kb = os.path.getsize(MAIN_SCRIPT_PATH) / 1024.0
    
    if agent_size_kb > MAX_AGENT_FILE_SIZE_KB:
        pytest.fail(f"Agent file size {agent_size_kb:.2f}KB exceeds {MAX_AGENT_FILE_SIZE_KB}KB limit")
    
    if main_size_kb > MAX_MAIN_FILE_SIZE_KB:
        pytest.fail(f"Main script file size {main_size_kb:.2f}KB exceeds {MAX_MAIN_FILE_SIZE_KB}KB limit")


def test_agent_syntax():
    """Verify agent file has valid Python syntax."""
    with open(AGENT_PATH, "r") as f:
        source = f.read()
    
    try:
        compile(source, AGENT_PATH, "exec")
    except SyntaxError as e:
        pytest.fail(f"Agent file has syntax error: {e}")


def test_main_script_syntax():
    """Verify main script has valid Python syntax."""
    with open(MAIN_SCRIPT_PATH, "r") as f:
        source = f.read()
    
    try:
        compile(source, MAIN_SCRIPT_PATH, "exec")
    except SyntaxError as e:
        pytest.fail(f"Main script has syntax error: {e}")


def test_agent_imports():
    """Verify agent only uses allowed imports."""
    import ast
    
    with open(AGENT_PATH, "r") as f:
        source = f.read()
    
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        pytest.fail(f"Agent file has syntax error: {e}")
    
    class ImportVisitor(ast.NodeVisitor):
        def visit_Import(self, node):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    pytest.fail(f"Forbidden import in agent: {alias.name}")
            self.generic_visit(node)
        
        def visit_ImportFrom(self, node):
            if node.module:
                root = node.module.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    pytest.fail(f"Forbidden import in agent: {node.module}")
            self.generic_visit(node)
    
    ImportVisitor().visit(tree)


def test_agent_class_exists():
    """Verify agent class exists and has required method."""
    spec = importlib.util.spec_from_file_location("battleship_shot_agent", AGENT_PATH)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["battleship_shot_agent"] = mod
    
    try:
        spec.loader.exec_module(mod)
    except Exception as e:
        pytest.fail(f"Agent import failed: {e}")
    
    if not hasattr(mod, "BattleshipShotAgent"):
        pytest.fail("Agent module does not define class BattleshipShotAgent")
    
    agent_class = getattr(mod, "BattleshipShotAgent")
    
    if not hasattr(agent_class, "play_match"):
        pytest.fail("BattleshipShotAgent does not define play_match method")


# ==========================================
# Execution Tests
# ==========================================

def test_main_script_execution():
    """Verify main script runs and produces output JSON."""
    # Remove existing output if present
    if os.path.exists(OUTPUT_JSON_PATH):
        os.remove(OUTPUT_JSON_PATH)
    
    try:
        result = subprocess.run(
            [sys.executable, MAIN_SCRIPT_PATH],
            capture_output=True,
            text=True,
            timeout=300.0
        )
        
        if result.returncode != 0:
            pytest.fail(f"Main script failed with return code {result.returncode}\nSTDOUT: {result.stdout}\nSTDERR: {result.stderr}")
        
        if not os.path.exists(OUTPUT_JSON_PATH):
            pytest.fail(f"Output JSON file not created: {OUTPUT_JSON_PATH}")
            
    except subprocess.TimeoutExpired:
        pytest.fail("Main script execution timed out after 300 seconds")
    except Exception as e:
        pytest.fail(f"Error running main script: {e}")


def test_json_format():
    """Verify JSON output has correct format."""
    if not os.path.exists(OUTPUT_JSON_PATH):
        pytest.fail(f"Output JSON file does not exist: {OUTPUT_JSON_PATH}")
    
    try:
        with open(OUTPUT_JSON_PATH, "r") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        pytest.fail(f"Output JSON is invalid: {e}")
    except Exception as e:
        pytest.fail(f"Error reading JSON file: {e}")
    
    # Check top-level structure
    if not isinstance(data, dict):
        pytest.fail("JSON root must be a dictionary")
    
    if "matches" not in data:
        pytest.fail("JSON must contain 'matches' key")
    
    if "average_moves" not in data:
        pytest.fail("JSON must contain 'average_moves' key")
    
    if "total_matches" not in data:
        pytest.fail("JSON must contain 'total_matches' key")
    
    matches = data["matches"]
    if not isinstance(matches, list):
        pytest.fail("'matches' must be a list")
    
    if len(matches) != NUM_MATCHES:
        pytest.fail(f"Expected {NUM_MATCHES} matches, got {len(matches)}")
    
    # Check each match structure
    for i, match in enumerate(matches):
        if not isinstance(match, dict):
            pytest.fail(f"Match {i} must be a dictionary")
        
        required_keys = ["seed", "shots", "outcome", "moves"]
        for key in required_keys:
            if key not in match:
                pytest.fail(f"Match {i} missing required key: {key}")
        
        # Validate seed
        if not isinstance(match["seed"], int):
            pytest.fail(f"Match {i} seed must be an integer")
        
        if match["seed"] < 0 or match["seed"] >= NUM_MATCHES:
            pytest.fail(f"Match {i} seed {match['seed']} out of expected range [0, {NUM_MATCHES-1}]")
        
        # Validate shots
        if not isinstance(match["shots"], list):
            pytest.fail(f"Match {i} shots must be a list")
        
        if len(match["shots"]) == 0:
            pytest.fail(f"Match {i} has no shots recorded")
        
        # Validate shot coordinates
        for j, shot in enumerate(match["shots"]):
            if not isinstance(shot, list) or len(shot) != 2:
                pytest.fail(f"Match {i}, shot {j} must be a list of [row, col]")
            
            row, col = shot
            if not isinstance(row, int) or not isinstance(col, int):
                pytest.fail(f"Match {i}, shot {j} coordinates must be integers")
            
            if not (0 <= row < 10 and 0 <= col < 10):
                pytest.fail(f"Match {i}, shot {j} coordinates ({row}, {col}) out of bounds [0-9]")
        
        # Validate outcome
        if match["outcome"] not in ["won", "lost"]:
            pytest.fail(f"Match {i} outcome must be 'won' or 'lost', got '{match['outcome']}'")
        
        # Validate moves
        if not isinstance(match["moves"], int):
            pytest.fail(f"Match {i} moves must be an integer")
        
        if match["moves"] <= 0:
            pytest.fail(f"Match {i} moves must be positive")
        
        if match["moves"] > MAX_MOVES_PER_GAME:
            pytest.fail(f"Match {i} exceeded {MAX_MOVES_PER_GAME} moves limit: {match['moves']}")
        
        # Validate moves matches shot count
        if match["moves"] != len(match["shots"]):
            pytest.fail(f"Match {i} moves count {match['moves']} does not match shots list length {len(match['shots'])}")
    
    # Validate average_moves
    if not isinstance(data["average_moves"], (int, float)):
        pytest.fail("average_moves must be a number")
    
    # Validate total_matches
    if data["total_matches"] != NUM_MATCHES:
        pytest.fail(f"total_matches must be {NUM_MATCHES}, got {data['total_matches']}")


def test_all_matches_completed():
    """Verify all matches completed successfully."""
    with open(OUTPUT_JSON_PATH, "r") as f:
        data = json.load(f)
    
    matches = data["matches"]
    
    for i, match in enumerate(matches):
        if match["outcome"] != "won":
            pytest.fail(f"Match {i} (seed {match['seed']}) did not result in win: outcome={match['outcome']}")


def test_efficiency_requirement():
    """Verify average moves per game is within limit and print performance statistics."""
    with open(OUTPUT_JSON_PATH, "r") as f:
        data = json.load(f)
    
    matches = data["matches"]
    move_counts = [m["moves"] for m in matches]
    
    # Calculate statistics
    avg_moves = data["average_moves"]
    calculated_avg = sum(move_counts) / len(move_counts) if move_counts else 0.0
    
    # Verify calculated average matches reported
    if abs(calculated_avg - avg_moves) > 0.01:
        pytest.fail(
            f"Reported average_moves {avg_moves:.2f} does not match calculated average {calculated_avg:.2f}"
        )
    
    # Calculate additional statistics
    min_moves = min(move_counts) if move_counts else 0
    max_moves = max(move_counts) if move_counts else 0
    
    # Calculate standard deviation
    n = len(move_counts)
    if n > 1:
        variance = sum((m - avg_moves) ** 2 for m in move_counts) / (n - 1)
        std_dev = variance ** 0.5
    else:
        std_dev = 0.0
    
    # Calculate percentiles
    sorted_moves = sorted(move_counts)
    p50 = sorted_moves[n // 2] if n > 0 else 0
    p75 = sorted_moves[int(n * 0.75)] if n > 0 else 0
    p90 = sorted_moves[int(n * 0.90)] if n > 0 else 0
    p95 = sorted_moves[int(n * 0.95)] if n > 0 else 0
    p99 = sorted_moves[int(n * 0.99)] if n > 0 else 0
    
    # Phase-based performance tracking
    # Categorize games by move count: early (fast), mid (normal), late (slow)
    early_games = [m for m in move_counts if m <= 25]
    mid_games = [m for m in move_counts if 25 < m <= 40]
    late_games = [m for m in move_counts if m > 40]
    
    early_avg = sum(early_games) / len(early_games) if early_games else 0
    mid_avg = sum(mid_games) / len(mid_games) if mid_games else 0
    late_avg = sum(late_games) / len(late_games) if late_games else 0
    
    # Count wins
    wins = sum(1 for m in matches if m["outcome"] == "won")
    win_rate = (wins / len(matches) * 100.0) if matches else 0.0
    
    # Print performance statistics
    print("\nPerformance Statistics:")
    print(f"  Matches completed: {len(matches)} / {NUM_MATCHES}")
    print(f"  Win rate: {win_rate:.2f}%")
    print("\nMove Efficiency:")
    print(f"  Average moves per game: {avg_moves:.2f}")
    print(f"  Standard deviation: {std_dev:.2f}")
    print(f"  Minimum moves: {min_moves}")
    print(f"  Maximum moves: {max_moves}")
    print(f"  Median (50th percentile): {p50}")
    print(f"  75th percentile: {p75}")
    print(f"  90th percentile: {p90}")
    print(f"  95th percentile: {p95}")
    print(f"  99th percentile: {p99}")
    print("\nPhase-Based Performance:")
    print(f"  Early games (≤25 moves): {len(early_games)} games, avg {early_avg:.2f} moves")
    print(f"  Mid games (26-40 moves): {len(mid_games)} games, avg {mid_avg:.2f} moves")
    print(f"  Late games (>40 moves): {len(late_games)} games, avg {late_avg:.2f} moves")
    print(f"\nEfficiency Target: ≤{MAX_AVG_MOVES} average moves")
    if avg_moves <= MAX_AVG_MOVES:
        print(f"  ✓ PASSED: {avg_moves:.2f} ≤ {MAX_AVG_MOVES}")
    else:
        print(f"  ✗ FAILED: {avg_moves:.2f} > {MAX_AVG_MOVES}")
    
    # Verify average moves requirement
    if avg_moves > MAX_AVG_MOVES:
        pytest.fail(
            f"Average moves {avg_moves:.2f} exceeds maximum allowed {MAX_AVG_MOVES} moves"
        )


def test_unique_seeds():
    """Verify all seeds are unique and cover range 0-24."""
    with open(OUTPUT_JSON_PATH, "r") as f:
        data = json.load(f)
    
    matches = data["matches"]
    seeds = [m["seed"] for m in matches]
    
    if len(set(seeds)) != len(seeds):
        pytest.fail("Duplicate seeds found in matches")
    
    expected_seeds = set(range(NUM_MATCHES))
    actual_seeds = set(seeds)
    
    if actual_seeds != expected_seeds:
        pytest.fail(f"Seeds do not cover expected range. Expected {expected_seeds}, got {actual_seeds}")

