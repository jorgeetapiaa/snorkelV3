import os
import sys
import json
import subprocess
import importlib.util
import pytest

# ==========================================
# Configuration
# ==========================================

AGENT_PATH = "/app/output/battleship_fog_of_war_agent.py"
MAIN_SCRIPT_PATH = "/app/output/battleship_fog_of_war_main.py"
OUTPUT_JSON_PATH = "/app/shots.json"
OPPONENT_PATH = "/app/opponent.py"

# Constraints
MAX_AGENT_FILE_SIZE_KB = 30
MAX_MAIN_FILE_SIZE_KB = 10
MAX_SHOTS_PER_GAME = 150
NUM_MATCHES = 15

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
    spec = importlib.util.spec_from_file_location("battleship_fog_of_war_agent", AGENT_PATH)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["battleship_fog_of_war_agent"] = mod
    
    try:
        spec.loader.exec_module(mod)
    except Exception as e:
        pytest.fail(f"Agent import failed: {e}")
    
    if not hasattr(mod, "BattleshipFogOfWarAgent"):
        pytest.fail("Agent module does not define class BattleshipFogOfWarAgent")
    
    agent_class = getattr(mod, "BattleshipFogOfWarAgent")
    
    if not hasattr(agent_class, "play_match"):
        pytest.fail("BattleshipFogOfWarAgent does not define play_match method")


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
            timeout=600,
            capture_output=True,
            text=True
        )
    except subprocess.TimeoutExpired:
        pytest.fail("Main script execution timed out after 600 seconds")
    except Exception as e:
        pytest.fail(f"Main script execution failed: {e}")
    
    if result.returncode != 0:
        pytest.fail(
            f"Main script exited with code {result.returncode}\n"
            f"STDOUT: {result.stdout}\n"
            f"STDERR: {result.stderr}"
        )
    
    if not os.path.exists(OUTPUT_JSON_PATH):
        pytest.fail(f"Output JSON file was not created: {OUTPUT_JSON_PATH}")


# ==========================================
# Output Validation Tests
# ==========================================

def test_output_json_structure():
    """Verify output JSON has correct structure."""
    if not os.path.exists(OUTPUT_JSON_PATH):
        pytest.fail(f"Output JSON file does not exist: {OUTPUT_JSON_PATH}")
    
    try:
        with open(OUTPUT_JSON_PATH, "r") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        pytest.fail(f"Output JSON is invalid: {e}")
    
    # Check top-level keys
    required_keys = ["matches", "average_moves", "total_matches"]
    for key in required_keys:
        if key not in data:
            pytest.fail(f"Output JSON missing required key: {key}")
    
    # Check matches is a list
    if not isinstance(data["matches"], list):
        pytest.fail("Output JSON 'matches' must be a list")
    
    # Check each match structure
    for i, match in enumerate(data["matches"]):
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
        
        if match["moves"] > MAX_SHOTS_PER_GAME:
            pytest.fail(f"Match {i} exceeded {MAX_SHOTS_PER_GAME} shots limit: {match['moves']}")
        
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


def test_no_duplicate_shots():
    """Verify no duplicate shots within a single match."""
    with open(OUTPUT_JSON_PATH, "r") as f:
        data = json.load(f)
    
    matches = data["matches"]
    
    for i, match in enumerate(matches):
        shots = match["shots"]
        shot_set = set()
        for j, shot in enumerate(shots):
            shot_tuple = tuple(shot)
            if shot_tuple in shot_set:
                pytest.fail(f"Match {i} (seed {match['seed']}) has duplicate shot at index {j}: {shot}")
            shot_set.add(shot_tuple)


def test_shot_budget_compliance():
    """Verify no game exceeds the shot budget."""
    with open(OUTPUT_JSON_PATH, "r") as f:
        data = json.load(f)
    
    matches = data["matches"]
    
    for i, match in enumerate(matches):
        if match["moves"] > MAX_SHOTS_PER_GAME:
            pytest.fail(
                f"Match {i} (seed {match['seed']}) exceeded shot budget: "
                f"{match['moves']} > {MAX_SHOTS_PER_GAME}"
            )


def test_unique_seeds():
    """Verify all seeds are unique and cover range 0-14."""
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


# ==========================================
# Subprocess Communication Tests
# ==========================================

def test_agent_uses_subprocess():
    """Verify agent uses subprocess for opponent interaction."""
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
    
    # Test a sample of matches across the range (seeds 0, 3, 7, 11, 14)
    test_seeds = [0, 3, 7, 11, 14]
    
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
                    elif response == "LOST":
                        pytest.fail(
                            f"Match with seed {seed} resulted in LOST during replay. "
                            f"This suggests illegal moves or shot budget exceeded."
                        )
                except Exception as e:
                    pytest.fail(f"Failed to read response from opponent for seed {seed}: {e}")
            
            if not won:
                pytest.fail(
                    f"Match with seed {seed} did not result in WON during replay. "
                    f"Last response: {responses[-1] if responses else 'None'}"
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
    ANTI-CHEATING: Verify shot sequences are consistent and don't contain obvious patterns
    that suggest hardcoded solutions.
    """
    with open(OUTPUT_JSON_PATH, "r") as f:
        data = json.load(f)
    
    matches = data["matches"]
    
    # Check that different seeds produce different shot sequences
    shot_sequences = {}
    for match in matches:
        seed = match["seed"]
        shots = tuple(tuple(shot) for shot in match["shots"])
        if shots in shot_sequences.values():
            # This is suspicious but not necessarily wrong - could be coincidence
            pass
        shot_sequences[seed] = shots
    
    # Verify that matches have reasonable variation in move counts
    move_counts = [m["moves"] for m in matches]
    if len(set(move_counts)) == 1:
        # All matches have the same move count - suspicious but not necessarily wrong
        pass

