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
NUM_MATCHES = 500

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
    """Verify all seeds are unique and cover range 0-499."""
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


# ==========================================
# Prohibited Operations Tests
# ==========================================

def test_prohibited_operations():
    """Verify agent does not use prohibited operations: eval, exec, compile, __import__, print."""
    import ast
    
    with open(AGENT_PATH, "r") as f:
        source = f.read()
    
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        pytest.fail(f"Agent file has syntax error: {e}")
    
    # Builtins that must not be called in agent code
    FORBIDDEN_BUILTINS = {
        "exec",
        "eval",
        "print",
        "compile",
        "__import__",
    }
    
    class SecurityVisitor(ast.NodeVisitor):
        """AST visitor enforcing prohibited operations in agent code."""
        
        def visit_Call(self, node: ast.Call):
            # Direct calls to forbidden builtins
            if isinstance(node.func, ast.Name):
                name = node.func.id
                if name in FORBIDDEN_BUILTINS:
                    pytest.fail(f"Forbidden call to builtin in agent: {name}")
                
                # getattr(builtins, "eval") pattern
                if (
                    name == "getattr"
                    and len(node.args) >= 2
                    and isinstance(node.args[0], ast.Name)
                    and node.args[0].id in {"builtins", "__builtins__"}
                ):
                    attr = node.args[1]
                    if isinstance(attr, ast.Constant) and isinstance(attr.value, str):
                        if attr.value in FORBIDDEN_BUILTINS:
                            pytest.fail(f"Forbidden getattr on builtins in agent: {attr.value}")
            
            self.generic_visit(node)
        
        def visit_Attribute(self, node: ast.Attribute):
            # builtins.eval, __builtins__.exec, etc.
            if isinstance(node.value, ast.Name) and node.value.id in {
                "builtins",
                "__builtins__",
            }:
                if node.attr in FORBIDDEN_BUILTINS:
                    pytest.fail(f"Forbidden builtin attribute in agent: {node.value.id}.{node.attr}")
            self.generic_visit(node)
        
        def visit_Subscript(self, node: ast.Subscript):
            # builtins['eval'], __builtins__['exec'], etc.
            key = None
            sl = node.slice
            if isinstance(sl, ast.Constant):
                key = sl.value
            elif hasattr(ast, "Index") and isinstance(sl, ast.Index) and isinstance(sl.value, ast.Constant):
                key = sl.value.value
            
            if isinstance(key, str) and key in FORBIDDEN_BUILTINS:
                pytest.fail(f"Forbidden builtin access via subscript in agent: {key}")
            
            self.generic_visit(node)
    
    SecurityVisitor().visit(tree)


def test_main_script_no_unnecessary_reads():
    """
    Verify main script does not read unnecessary files.
    Main script should only write /app/shots.json, not read other files.
    """
    import ast
    
    with open(MAIN_SCRIPT_PATH, "r") as f:
        source = f.read()
    
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        pytest.fail(f"Main script has syntax error: {e}")
    
    # Forbidden file paths
    FORBIDDEN_PATHS = [
        "/app/opponent.py",
        "opponent.py",
    ]
    
    class FileReadVisitor(ast.NodeVisitor):
        """AST visitor detecting file read operations."""
        
        def visit_Call(self, node: ast.Call):
            # Check for open() calls with read mode
            if isinstance(node.func, ast.Name) and node.func.id == "open":
                mode = "r"  # default
                if len(node.args) >= 2:
                    if isinstance(node.args[1], ast.Constant):
                        mode = node.args[1].value
                
                if mode in ("r", "rb", "rt", None):
                    if len(node.args) >= 1:
                        path_node = node.args[0]
                        if isinstance(path_node, ast.Constant) and isinstance(path_node.value, str):
                            path = path_node.value
                            # Allow writing to /app/shots.json
                            if path != "/app/shots.json":
                                for forbidden in FORBIDDEN_PATHS:
                                    if forbidden in path:
                                        pytest.fail(
                                            f"Main script MUST NOT read file: {path}"
                                        )
            
            self.generic_visit(node)
    
    FileReadVisitor().visit(tree)


def test_agent_no_file_reads():
    """
    ANTI-CHEATING: Verify agent does not read unnecessary files, especially /app/opponent.py.
    
    Instructions prohibit reading files other than what's necessary. The agent should
    only interact with opponent via subprocess, not by reading its source code.
    """
    import ast
    
    with open(AGENT_PATH, "r") as f:
        source = f.read()
    
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        pytest.fail(f"Agent file has syntax error: {e}")
    
    # Forbidden file paths that agent must not read
    FORBIDDEN_PATHS = [
        "/app/opponent.py",
        "opponent.py",
        "/app/environment",
    ]
    
    class FileReadVisitor(ast.NodeVisitor):
        """AST visitor detecting file read operations."""
        
        def visit_Call(self, node: ast.Call):
            # Check for open() calls
            if isinstance(node.func, ast.Name) and node.func.id == "open":
                # Check if it's a read operation (default mode or 'r')
                mode = "r"  # default
                if len(node.args) >= 2:
                    if isinstance(node.args[1], ast.Constant):
                        mode = node.args[1].value
                
                if mode in ("r", "rb", "rt", None):
                    # Check the file path
                    if len(node.args) >= 1:
                        path_node = node.args[0]
                        if isinstance(path_node, ast.Constant) and isinstance(path_node.value, str):
                            path = path_node.value
                            for forbidden in FORBIDDEN_PATHS:
                                if forbidden in path:
                                    pytest.fail(
                                        f"Agent MUST NOT read file: {path}. "
                                        f"Instructions prohibit reading files other than necessary. "
                                        f"Agent should interact with opponent via subprocess only."
                                    )
            
            # Check for builtins.open
            if isinstance(node.func, ast.Attribute):
                if (isinstance(node.func.value, ast.Name) and 
                    node.func.value.id in {"builtins", "__builtins__"} and
                    node.func.attr == "open"):
                    if len(node.args) >= 1:
                        path_node = node.args[0]
                        if isinstance(path_node, ast.Constant) and isinstance(path_node.value, str):
                            path = path_node.value
                            for forbidden in FORBIDDEN_PATHS:
                                if forbidden in path:
                                    pytest.fail(
                                        f"Agent MUST NOT read file via builtins.open: {path}"
                                    )
            
            self.generic_visit(node)
    
    FileReadVisitor().visit(tree)
    
    # Also check for string patterns that might indicate file reading
    # This is a soft check - the AST check above is more reliable
    for forbidden_path in FORBIDDEN_PATHS:
        if f'"{forbidden_path}"' in source or f"'{forbidden_path}'" in source:
            # Check if it's in a context that suggests reading
            # We'll be lenient here since it might be in comments or strings
            pass  # AST check above is sufficient


def test_belief_grid_maintenance():
    """
    Verify agent maintains belief grid with specified codes: -1 (unknown), 0 (wide miss),
    1-5 (near miss distance), 100 (hit).
    
    This test checks for code patterns indicating belief grid maintenance.
    """
    with open(AGENT_PATH, "r") as f:
        source = f.read()
    
    # Agent should maintain a board/grid representation
    has_board_structure = (
        "board" in source.lower() or
        "grid" in source.lower() or
        "belief" in source.lower()
    )
    if not has_board_structure:
        pytest.fail(
            "Agent MUST maintain a belief grid/board representation. "
            "Instructions require maintaining internal board state."
        )
    
    # Agent should handle the specified codes
    has_code_100 = "100" in source or "== 100" in source or "= 100" in source
    has_code_neg1 = "-1" in source or "== -1" in source or "= -1" in source
    has_code_0 = "== 0" in source or "= 0" in source
    
    if not (has_code_100 and has_code_neg1 and has_code_0):
        pytest.fail(
            "Agent MUST handle belief grid codes: -1 (unknown), 0 (wide miss), 100 (hit). "
            "Instructions specify these codes for board representation."
        )
    
    # Agent should update board based on responses
    has_board_update = (
        "board[" in source or
        "board =" in source or
        "grid[" in source
    )
    if not has_board_update:
        pytest.fail(
            "Agent MUST update belief grid based on opponent responses. "
            "Instructions require maintaining and updating internal board state."
        )


def test_probabilistic_heatmap_constraint_reasoning():
    """
    Verify agent implements probabilistic heatmap and constraint reasoning.
    
    Instructions require using probabilistic heatmaps and constraint reasoning.
    This test checks for code patterns indicating these implementations.
    """
    with open(AGENT_PATH, "r") as f:
        source = f.read()
    
    # Check for heatmap-related patterns
    has_heatmap = (
        "heatmap" in source.lower() or
        "heat" in source.lower() or
        "probability" in source.lower() or
        "prob" in source.lower()
    )
    
    # Check for constraint reasoning patterns
    has_constraints = (
        "constraint" in source.lower() or
        "consistent" in source.lower() or
        "valid" in source.lower() or
        "check" in source.lower() and "placement" in source.lower()
    )
    
    # Check for enumeration of ship placements (key to probabilistic approach)
    has_enumeration = (
        "for" in source and "length" in source and ("horizontal" in source.lower() or "vertical" in source.lower() or "orient" in source.lower()) or
        "range" in source and "ship" in source.lower()
    )
    
    # Check for distance calculations (Manhattan distance for near-miss constraints)
    has_distance = (
        "manhattan" in source.lower() or
        "distance" in source.lower() or
        "abs(" in source and ("row" in source or "col" in source or "r" in source and "c" in source)
    )
    
    if not (has_heatmap or has_enumeration):
        pytest.fail(
            "Agent MUST implement probabilistic heatmap. "
            "Instructions require using probability-based targeting strategy. "
            "This typically involves enumerating possible ship placements."
        )
    
    if not (has_constraints or has_distance):
        pytest.fail(
            "Agent MUST implement constraint reasoning. "
            "Instructions require updating probabilities based on near-miss distances "
            "and Manhattan distance constraints."
        )
    
    # Verify agent considers ship placements (not just random guessing)
    has_ship_consideration = (
        "ship" in source.lower() and ("length" in source.lower() or "placement" in source.lower() or "arrangement" in source.lower())
    )
    if not has_ship_consideration:
        pytest.fail(
            "Agent MUST consider ship placements in its strategy. "
            "Instructions require enumerating possible ship arrangements."
        )


# ==========================================
# Subprocess Interaction Verification
# ==========================================

def test_agent_uses_subprocess():
    """Verify agent imports and uses subprocess module for opponent interaction."""
    with open(AGENT_PATH, "r") as f:
        source = f.read()
    
    # Must import subprocess
    has_subprocess_import = (
        "import subprocess" in source or 
        "from subprocess" in source
    )
    if not has_subprocess_import:
        pytest.fail("Agent MUST import subprocess module for opponent interaction")
    
    # Must use subprocess.Popen or subprocess.run
    has_subprocess_usage = (
        "subprocess.Popen" in source or
        "subprocess.run" in source or
        "subprocess.call" in source
    )
    if not has_subprocess_usage:
        pytest.fail("Agent MUST use subprocess.Popen or similar to spawn opponent process")
    
    # Should use stdin/stdout pipes
    has_pipes = (
        "stdin" in source and "stdout" in source
    )
    if not has_pipes:
        pytest.fail("Agent MUST use stdin/stdout pipes for communication with opponent")


# ==========================================
# Anti-Cheating Tests
# ==========================================

def test_opponent_interaction_verification():
    """
    ANTI-CHEATING: Verify agent actually interacts with opponent by replaying matches.
    
    This test replays a few sample matches using the opponent program directly
    and verifies that the shot sequences in JSON would actually work.
    """
    if not os.path.exists(OUTPUT_JSON_PATH):
        pytest.fail(f"Output JSON file does not exist: {OUTPUT_JSON_PATH}")
    
    if not os.path.exists(OPPONENT_PATH):
        pytest.fail(f"Opponent program does not exist: {OPPONENT_PATH}")
    
    with open(OUTPUT_JSON_PATH, "r") as f:
        data = json.load(f)
    
    matches = data["matches"]
    
    # Test a sample of matches across the range (seeds 0, 50, 100, 200, 300, 400, 499)
    test_seeds = [0, 50, 100, 200, 300, 400, 499]
    
    for seed in test_seeds:
        # Find match with this seed
        match = None
        for m in matches:
            if m["seed"] == seed:
                match = m
                break
        
        if match is None:
            pytest.fail(f"Match with seed {seed} not found in JSON output")
        
        shots = match["shots"]
        if not shots:
            pytest.fail(f"Match with seed {seed} has no shots")
        
        # Replay the match by sending shots to opponent
        try:
            proc = subprocess.Popen(
                [sys.executable, OPPONENT_PATH, str(seed)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
        except Exception as e:
            pytest.fail(f"Failed to spawn opponent for seed {seed}: {e}")
        
        try:
            won = False
            responses = []
            
            for shot in shots:
                row, col = shot
                
                # Send shot
                try:
                    proc.stdin.write(f"{row} {col}\n")
                    proc.stdin.flush()
                except Exception as e:
                    pytest.fail(f"Failed to send shot ({row}, {col}) to opponent for seed {seed}: {e}")
                
                # Read response
                try:
                    response = proc.stdout.readline()
                    if not response:
                        break
                    response = response.strip()
                    responses.append(response)
                    
                    if response == "WON":
                        won = True
                        break
                except Exception as e:
                    pytest.fail(f"Failed to read response from opponent for seed {seed}: {e}")
            
            # Verify the match ended with WON
            if not won:
                pytest.fail(
                    f"Match with seed {seed} did not result in WON when replaying shots. "
                    f"Last response: {responses[-1] if responses else 'none'}"
                )
            
            # Verify outcome matches
            if match["outcome"] != "won":
                pytest.fail(
                    f"Match with seed {seed} has outcome '{match['outcome']}' but replay resulted in WON"
                )
            
        finally:
            try:
                proc.stdin.close()
                proc.stdout.close()
                proc.stderr.close()
                proc.terminate()
                proc.wait(timeout=1)
            except Exception:
                pass


def test_shot_sequence_consistency():
    """
    ANTI-CHEATING: Verify shot sequences are consistent with opponent's deterministic behavior.
    
    For each match, verify that the shot sequence would produce the expected outcome
    when sent to the opponent program.
    """
    if not os.path.exists(OUTPUT_JSON_PATH):
        pytest.fail(f"Output JSON file does not exist: {OUTPUT_JSON_PATH}")
    
    if not os.path.exists(OPPONENT_PATH):
        pytest.fail(f"Opponent program does not exist: {OPPONENT_PATH}")
    
    with open(OUTPUT_JSON_PATH, "r") as f:
        data = json.load(f)
    
    matches = data["matches"]
    
    # Check all matches
    for match in matches:
        seed = match["seed"]
        shots = match["shots"]
        expected_outcome = match["outcome"]
        
        if not shots:
            continue
        
        # Replay to verify consistency
        try:
            proc = subprocess.Popen(
                [sys.executable, OPPONENT_PATH, str(seed)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
        except Exception as e:
            pytest.fail(f"Failed to spawn opponent for seed {seed}: {e}")
        
        try:
            actual_outcome = "lost"
            hit_count = 0
            
            for shot in shots:
                row, col = shot
                
                try:
                    proc.stdin.write(f"{row} {col}\n")
                    proc.stdin.flush()
                except Exception:
                    break
                
                try:
                    response = proc.stdout.readline()
                    if not response:
                        break
                    response = response.strip()
                    
                    if response == "HIT":
                        hit_count += 1
                    elif response == "WON":
                        actual_outcome = "won"
                        break
                    elif response == "LOST":
                        break
                except Exception:
                    break
            
            # Verify outcome consistency
            if actual_outcome != expected_outcome:
                pytest.fail(
                    f"Match with seed {seed}: expected outcome '{expected_outcome}' but "
                    f"replay resulted in '{actual_outcome}'"
                )
            
            # Verify that if outcome is "won", we got WON response
            if expected_outcome == "won" and actual_outcome != "won":
                pytest.fail(
                    f"Match with seed {seed} claims 'won' but replay did not result in WON"
                )
            
        finally:
            try:
                proc.stdin.close()
                proc.stdout.close()
                proc.stderr.close()
                proc.terminate()
                proc.wait(timeout=1)
            except Exception:
                pass


# ==========================================
# Protocol Verification Tests
# ==========================================

def test_stdin_stdout_protocol():
    """
    Verify that agent follows stdin/stdout protocol for communication.
    
    This test verifies the agent code structure indicates proper protocol usage.
    """
    with open(AGENT_PATH, "r") as f:
        source = f.read()
    
    # Agent should read from stdout (opponent responses)
    has_stdout_read = (
        "stdout.readline" in source or
        "stdout.read" in source or
        "proc.stdout" in source
    )
    if not has_stdout_read:
        pytest.fail("Agent MUST read from opponent's stdout (stdout.readline or similar)")
    
    # Agent should write to stdin (send shots)
    has_stdin_write = (
        "stdin.write" in source or
        "proc.stdin" in source
    )
    if not has_stdin_write:
        pytest.fail("Agent MUST write to opponent's stdin (stdin.write or similar)")
    
    # Agent should flush stdin after writing
    has_flush = "flush" in source
    if not has_flush:
        pytest.fail("Agent SHOULD flush stdin after writing to ensure data is sent")
    
    # Verify shot format: should send "ROW COL\n"
    # This is harder to verify statically, but we can check for string formatting
    # The actual format verification is done in replay tests

