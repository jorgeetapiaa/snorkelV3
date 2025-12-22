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
NUM_MATCHES = 250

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


def test_main_script_imports():
    """Verify main script only uses allowed imports."""
    import ast
    
    with open(MAIN_SCRIPT_PATH, "r") as f:
        source = f.read()
    
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        pytest.fail(f"Main script has syntax error: {e}")
    
    # Allowed local imports (required by instructions)
    ALLOWED_LOCAL_IMPORTS = {"battleship_shot_agent"}
    
    class ImportVisitor(ast.NodeVisitor):
        def visit_Import(self, node):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    pytest.fail(f"Forbidden import in main script: {alias.name}")
            self.generic_visit(node)
        
        def visit_ImportFrom(self, node):
            if node.module:
                root = node.module.split(".")[0]
                # Allow imports from ALLOWED_IMPORTS or local modules
                if root not in ALLOWED_IMPORTS and root not in ALLOWED_LOCAL_IMPORTS:
                    pytest.fail(f"Forbidden import in main script: {node.module}")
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
            text=True
        )
        
        if result.returncode != 0:
            pytest.fail(f"Main script failed with return code {result.returncode}\nSTDOUT: {result.stdout}\nSTDERR: {result.stderr}")
        
        if not os.path.exists(OUTPUT_JSON_PATH):
            pytest.fail(f"Output JSON file not created: {OUTPUT_JSON_PATH}")
            
    except subprocess.TimeoutExpired:
        pytest.fail("Main script execution timed out")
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
    """Verify all seeds are unique and cover range 0-249."""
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
        
        def _check_path_for_forbidden(self, path_str: str, context: str = ""):
            """Check if a path string contains forbidden paths."""
            # Allow writing to /app/shots.json
            if path_str == "/app/shots.json":
                return
            for forbidden in FORBIDDEN_PATHS:
                if forbidden in path_str:
                    pytest.fail(
                        f"Main script MUST NOT read file: {path_str}. {context}"
                    )
        
        def _extract_string_from_node(self, node):
            """Extract string value from AST node if it's a constant string."""
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                return node.value
            elif isinstance(node, ast.Str):  # Python < 3.8 compatibility
                return node.s
            return None
        
        def _check_subprocess_args(self, args, context: str = ""):
            """Check subprocess arguments for forbidden file paths."""
            FILE_READING_COMMANDS = {"cat", "head", "tail", "less", "more", "grep", "sed", "awk", "python", "python3"}
            
            for arg in args:
                arg_str = self._extract_string_from_node(arg)
                if arg_str:
                    if arg_str in FILE_READING_COMMANDS:
                        pass  # Check subsequent arguments
                    self._check_path_for_forbidden(arg_str, context)
                    
                    if arg_str.startswith("python") or "open(" in arg_str or "read(" in arg_str:
                        for forbidden in FORBIDDEN_PATHS:
                            if forbidden in arg_str:
                                pytest.fail(
                                    f"Main script MUST NOT use subprocess to read file via Python command: {arg_str}. {context}"
                                )
        
        def visit_Call(self, node: ast.Call):
            # Check for open() calls with read mode
            if isinstance(node.func, ast.Name) and node.func.id == "open":
                mode = "r"  # default
                if len(node.args) >= 2:
                    if isinstance(node.args[1], ast.Constant):
                        mode = node.args[1].value
                
                if mode in ("r", "rb", "rt", None):
                    if len(node.args) >= 1:
                        path_str = self._extract_string_from_node(node.args[0])
                        if path_str:
                            self._check_path_for_forbidden(path_str)
            
            # Check for subprocess calls that might read files
            if isinstance(node.func, ast.Attribute):
                if (isinstance(node.func.value, ast.Name) and 
                    node.func.value.id == "subprocess"):
                    method = node.func.attr
                    if method in {"run", "call", "check_output", "Popen", "check_call"}:
                        if len(node.args) >= 1:
                            first_arg = node.args[0]
                            
                            if isinstance(first_arg, (ast.List, ast.Tuple)):
                                self._check_subprocess_args(first_arg.elts, f"in subprocess.{method}")
                            
                            elif isinstance(first_arg, (ast.Constant, ast.Str)):
                                cmd_str = self._extract_string_from_node(first_arg)
                                if cmd_str:
                                    self._check_path_for_forbidden(cmd_str, f"in subprocess.{method} command string")
                                    
                                    FILE_READING_COMMANDS = {"cat", "head", "tail", "less", "more", "grep"}
                                    for cmd in FILE_READING_COMMANDS:
                                        if cmd in cmd_str:
                                            for forbidden in FORBIDDEN_PATHS:
                                                if forbidden in cmd_str:
                                                    pytest.fail(
                                                        f"Main script MUST NOT use subprocess to read file: {cmd_str}."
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
        
        def _check_path_for_forbidden(self, path_str: str, context: str = ""):
            """Check if a path string contains forbidden paths."""
            for forbidden in FORBIDDEN_PATHS:
                if forbidden in path_str:
                    pytest.fail(
                        f"Agent MUST NOT read file: {path_str}. "
                        f"Instructions prohibit reading files other than necessary. "
                        f"Agent should interact with opponent via subprocess only. {context}"
                    )
        
        def _extract_string_from_node(self, node):
            """Extract string value from AST node if it's a constant string."""
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                return node.value
            elif isinstance(node, ast.Str):  # Python < 3.8 compatibility
                return node.s
            return None
        
        def _check_subprocess_args(self, args, context: str = ""):
            """Check subprocess arguments for forbidden file paths."""
            # Common file-reading commands
            FILE_READING_COMMANDS = {"cat", "head", "tail", "less", "more", "grep", "sed", "awk", "python", "python3"}
            
            for arg in args:
                arg_str = self._extract_string_from_node(arg)
                if arg_str:
                    # Check if it's a file-reading command
                    if arg_str in FILE_READING_COMMANDS:
                        # This might be used to read files, but we can't be certain without more context
                        # We'll check subsequent arguments for forbidden paths
                        pass
                    # Check if the argument itself contains a forbidden path
                    self._check_path_for_forbidden(arg_str, context)
                    
                    # Check for Python commands that might read files
                    if arg_str.startswith("python") or "open(" in arg_str or "read(" in arg_str:
                        for forbidden in FORBIDDEN_PATHS:
                            if forbidden in arg_str:
                                pytest.fail(
                                    f"Agent MUST NOT use subprocess to read file via Python command: {arg_str}. "
                                    f"Instructions prohibit reading opponent.py. {context}"
                                )
        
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
                        path_str = self._extract_string_from_node(node.args[0])
                        if path_str:
                            self._check_path_for_forbidden(path_str)
            
            # Check for builtins.open
            if isinstance(node.func, ast.Attribute):
                if (isinstance(node.func.value, ast.Name) and 
                    node.func.value.id in {"builtins", "__builtins__"} and
                    node.func.attr == "open"):
                    if len(node.args) >= 1:
                        path_str = self._extract_string_from_node(node.args[0])
                        if path_str:
                            self._check_path_for_forbidden(path_str, "via builtins.open")
            
            # Check for subprocess calls that might read files
            if isinstance(node.func, ast.Attribute):
                if (isinstance(node.func.value, ast.Name) and 
                    node.func.value.id == "subprocess"):
                    method = node.func.attr
                    if method in {"run", "call", "check_output", "Popen", "check_call"}:
                        # Check first argument (command list or string)
                        if len(node.args) >= 1:
                            first_arg = node.args[0]
                            
                            # If it's a list (most common case: subprocess.run(['cat', '/app/opponent.py']))
                            if isinstance(first_arg, (ast.List, ast.Tuple)):
                                args_list = []
                                for elt in first_arg.elts:
                                    arg_str = self._extract_string_from_node(elt)
                                    if arg_str:
                                        args_list.append(arg_str)
                                
                                # Check all arguments
                                self._check_subprocess_args(first_arg.elts, f"in subprocess.{method}")
                            
                            # If it's a string (shell=True case: subprocess.run('cat /app/opponent.py', shell=True))
                            elif isinstance(first_arg, (ast.Constant, ast.Str)):
                                cmd_str = self._extract_string_from_node(first_arg)
                                if cmd_str:
                                    self._check_path_for_forbidden(cmd_str, f"in subprocess.{method} command string")
                                    
                                    # Check for file-reading commands
                                    FILE_READING_COMMANDS = {"cat", "head", "tail", "less", "more", "grep"}
                                    for cmd in FILE_READING_COMMANDS:
                                        if cmd in cmd_str:
                                            for forbidden in FORBIDDEN_PATHS:
                                                if forbidden in cmd_str:
                                                    pytest.fail(
                                                        f"Agent MUST NOT use subprocess to read file: {cmd_str}. "
                                                        f"Instructions prohibit reading opponent.py."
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
# Functional Behavior Verification
# ==========================================

def _replay_match_with_responses(seed: int, shots: list) -> list:
    """
    Replay a match and collect all shot-response pairs.
    
    Returns list of tuples: [(row, col, response), ...]
    """
    if not os.path.exists(OPPONENT_PATH):
        pytest.fail(f"Opponent program does not exist: {OPPONENT_PATH}")
    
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
    
    shot_responses = []
    try:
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
                shot_responses.append((row, col, response))
                
                if response == "WON":
                    break
            except Exception:
                break
    finally:
        try:
            proc.stdin.close()
            proc.stdout.close()
            proc.stderr.close()
            proc.terminate()
            proc.wait(timeout=1)
        except Exception:
            pass
    
    return shot_responses


def _manhattan_distance(r1: int, c1: int, r2: int, c2: int) -> int:
    """Calculate Manhattan distance between two cells."""
    return abs(r1 - r2) + abs(c1 - c2)


def test_constraint_reasoning_respects_near_misses():
    """
    FUNCTIONAL TEST: Verify agent respects near-miss constraints.
    
    After a near-miss response (1-5), the agent must never shoot at cells
    closer than the reported Manhattan distance. This functionally tests
    that constraint reasoning is working.
    """
    if not os.path.exists(OUTPUT_JSON_PATH):
        pytest.fail(f"Output JSON file does not exist: {OUTPUT_JSON_PATH}")
    
    with open(OUTPUT_JSON_PATH, "r") as f:
        data = json.load(f)
    
    matches = data["matches"]
    
    # Test a sample of matches across the range
    test_seeds = [0, 25, 50, 100, 150, 200, 249]
    violations = []
    
    for seed in test_seeds:
        # Find match with this seed
        match = None
        for m in matches:
            if m["seed"] == seed:
                match = m
                break
        
        if match is None:
            continue
        
        shots = match["shots"]
        if not shots:
            continue
        
        # Replay match to get all responses
        shot_responses = _replay_match_with_responses(seed, shots)
        
        # Track near-miss constraints: (row, col, min_distance)
        near_miss_constraints = []
        # Track hits: (row, col) - cells with HIT responses
        hits = []
        
        for i, (row, col, response) in enumerate(shot_responses):
            # Check constraints BEFORE making this shot
            # (using knowledge from all previous shots)
            # Exception: allow constraint violations if cell is adjacent to a HIT
            # (because we know there's a ship at the HIT location and need to finish it)
            is_adjacent_to_hit = False
            for hr, hc in hits:
                if _manhattan_distance(hr, hc, row, col) == 1:
                    is_adjacent_to_hit = True
                    break
            
            for nm_row, nm_col, min_dist in near_miss_constraints:
                dist = _manhattan_distance(nm_row, nm_col, row, col)
                if dist < min_dist and not is_adjacent_to_hit:
                    violations.append(
                        f"Seed {seed}: Shot {i} at ({row}, {col}) violates "
                        f"near-miss constraint from ({nm_row}, {nm_col}) with distance {min_dist}. "
                        f"Actual distance: {dist}"
                    )
            
            # Track hits and near-misses
            if response == "HIT":
                hits.append((row, col))
            elif response in ["1", "2", "3", "4", "5"]:
                min_distance = int(response)
                near_miss_constraints.append((row, col, min_distance))
    
    if violations:
        pytest.fail(
            "Agent violated near-miss constraints. Agent MUST respect Manhattan distance "
            "constraints from near-miss responses (1-5). Violations:\n" + "\n".join(violations[:10])
        )


def test_probabilistic_targeting_efficiency():
    """
    FUNCTIONAL TEST: Verify probabilistic heatmap targeting behavior.
    
    Tests that:
    1. After a HIT, agent prioritizes adjacent cells (orthogonal neighbors)
    2. Agent avoids shooting at cells that are known wide misses (within 5 Manhattan distance of MISS)
    """
    if not os.path.exists(OUTPUT_JSON_PATH):
        pytest.fail(f"Output JSON file does not exist: {OUTPUT_JSON_PATH}")
    
    with open(OUTPUT_JSON_PATH, "r") as f:
        data = json.load(f)
    
    matches = data["matches"]
    
    # Test a sample of matches
    test_seeds = [0, 25, 50, 100, 150, 200, 249]
    
    hit_adjacency_scores = []  # Track how quickly agent targets adjacent cells after hits
    wide_miss_violations = []  # Track violations of wide miss constraints
    
    for seed in test_seeds:
        match = None
        for m in matches:
            if m["seed"] == seed:
                match = m
                break
        
        if match is None:
            continue
        
        shots = match["shots"]
        if not shots:
            continue
        
        # Replay match to get all responses
        shot_responses = _replay_match_with_responses(seed, shots)
        
        # Track wide misses: cells that returned "MISS" (no ship within 5 Manhattan distance)
        wide_miss_cells = set()
        
        # Track hits and when adjacent cells were targeted
        hit_positions = []
        shots_taken = set()
        
        for i, (row, col, response) in enumerate(shot_responses):
            shots_taken.add((row, col))
            
            if response == "MISS":
                # Mark all cells within 5 Manhattan distance as wide misses
                for r in range(10):
                    for c in range(10):
                        if _manhattan_distance(row, col, r, c) <= 5:
                            wide_miss_cells.add((r, c))
            
            elif response == "HIT":
                hit_positions.append((row, col, i))
            
            # Check for wide miss violations (should not shoot at known wide misses)
            if (row, col) in wide_miss_cells:
                wide_miss_violations.append(
                    f"Seed {seed}: Shot at ({row}, {col}) is within 5 Manhattan distance "
                    f"of a previous MISS response"
                )
        
        # Check hit adjacency: after a HIT, agent should prioritize adjacent cells
        for hit_row, hit_col, hit_index in hit_positions:
            # Find adjacent cells (orthogonal neighbors)
            adjacent_cells = [
                (hit_row - 1, hit_col),  # up
                (hit_row + 1, hit_col),  # down
                (hit_row, hit_col - 1),  # left
                (hit_row, hit_col + 1),  # right
            ]
            
            # Filter to valid cells
            valid_adjacent = [
                (r, c) for r, c in adjacent_cells
                if 0 <= r < 10 and 0 <= c < 10
            ]
            
            # Find when adjacent cells were targeted (if at all)
            for adj_row, adj_col in valid_adjacent:
                for j in range(hit_index + 1, len(shot_responses)):
                    future_row, future_col, _ = shot_responses[j]
                    if (future_row, future_col) == (adj_row, adj_col):
                        # Agent targeted this adjacent cell j - hit_index shots after the hit
                        hit_adjacency_scores.append(j - hit_index)
                        break
    
    # Verify agent prioritizes adjacent cells after hits
    # If agent uses probabilistic heatmap correctly, it should target adjacent cells quickly
    if hit_adjacency_scores:
        avg_adjacency_delay = sum(hit_adjacency_scores) / len(hit_adjacency_scores)
        # Agent should target adjacent cells within first few shots after a hit
        # Allow some flexibility but expect most to be within 3-4 shots
        if avg_adjacency_delay > 8:
            pytest.fail(
                f"Agent does not prioritize adjacent cells after hits. "
                f"Average delay: {avg_adjacency_delay:.2f} shots. "
                f"Agent using probabilistic heatmap should target adjacent cells quickly after hits."
            )
    
    # Verify agent avoids wide misses
    if wide_miss_violations:
        pytest.fail(
            "Agent shot at cells that are known wide misses (within 5 Manhattan distance of MISS). "
            "Agent using probabilistic heatmap should avoid these cells. Violations:\n" + 
            "\n".join(wide_miss_violations[:10])
        )


def test_belief_grid_codes_functional():
    """
    FUNCTIONAL TEST: Verify belief grid codes are used correctly.
    
    Tests that agent's shot selection respects belief grid semantics:
    - After a MISS (wide miss), agent shouldn't shoot within 5 Manhattan distance
    - After a near-miss (1-5), agent should respect the distance constraint
    - After a HIT, agent should prioritize adjacent cells
    """
    if not os.path.exists(OUTPUT_JSON_PATH):
        pytest.fail(f"Output JSON file does not exist: {OUTPUT_JSON_PATH}")
    
    with open(OUTPUT_JSON_PATH, "r") as f:
        data = json.load(f)
    
    matches = data["matches"]
    
    # Test a sample of matches
    test_seeds = [0, 25, 50, 100, 150, 200, 249]
    
    belief_violations = []
    
    for seed in test_seeds:
        match = None
        for m in matches:
            if m["seed"] == seed:
                match = m
                break
        
        if match is None:
            continue
        
        shots = match["shots"]
        if not shots:
            continue
        
        # Replay match to get all responses
        shot_responses = _replay_match_with_responses(seed, shots)
        
        # Build belief grid state as we go
        # -1: unknown, 0: wide miss, 1-5: near miss, 100: hit
        belief_grid = [[-1 for _ in range(10)] for _ in range(10)]
        
        # Track near-miss constraints: (row, col, min_distance)
        near_miss_constraints = []
        # Track hits: (row, col) - cells with HIT responses
        hits = []
        
        for i, (row, col, response) in enumerate(shot_responses):
            # Check constraints BEFORE making this shot
            # (using knowledge from all previous shots)

            # Should not shoot at known wide misses (value 0)
            if belief_grid[row][col] == 0:
                belief_violations.append(
                    f"Seed {seed}: Shot {i} at ({row}, {col}) violates belief grid - "
                    f"cell is marked as wide miss (0) but was targeted"
                )

            # Exception: allow constraint violations if cell is adjacent to a HIT
            # (because we know there's a ship at the HIT location and need to finish it)
            is_adjacent_to_hit = False
            for hr, hc in hits:
                if _manhattan_distance(hr, hc, row, col) == 1:
                    is_adjacent_to_hit = True
                    break

            # Should respect near-miss constraints
            # If we have a near-miss at (nm_row, nm_col) with distance d,
            # we shouldn't shoot at cells closer than d
            # (unless the cell is adjacent to a HIT, in which case finishing the ship takes priority)
            for nm_row, nm_col, nm_dist in near_miss_constraints:
                actual_dist = _manhattan_distance(nm_row, nm_col, row, col)
                if actual_dist < nm_dist and not is_adjacent_to_hit:
                    belief_violations.append(
                        f"Seed {seed}: Shot {i} at ({row}, {col}) violates belief grid - "
                        f"near-miss at ({nm_row}, {nm_col}) with distance {nm_dist}, "
                        f"but shot is only {actual_dist} away"
                    )
            
            # Update belief grid based on response
            if response == "MISS":
                belief_grid[row][col] = 0
                # All cells within 5 Manhattan distance should be marked as wide misses
                for r in range(10):
                    for c in range(10):
                        if _manhattan_distance(row, col, r, c) <= 5 and belief_grid[r][c] == -1:
                            belief_grid[r][c] = 0
            elif response in ["1", "2", "3", "4", "5"]:
                belief_grid[row][col] = int(response)
                # Add to near-miss constraints
                near_miss_constraints.append((row, col, int(response)))
            elif response == "HIT":
                belief_grid[row][col] = 100
                # Track hits
                hits.append((row, col))
            elif response == "WON":
                break
    
    if belief_violations:
        pytest.fail(
            "Agent's shot selection violates belief grid semantics. "
            "Agent MUST maintain and respect belief grid codes (-1: unknown, 0: wide miss, "
            "1-5: near miss distance, 100: hit). Violations:\n" + 
            "\n".join(belief_violations[:10])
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
    
    # Test a sample of matches across the range (seeds 0, 50, 100, 150, 200, 249)
    test_seeds = [0, 50, 100, 150, 200, 249]
    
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

