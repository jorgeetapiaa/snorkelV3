import os
import sys
import ast
import importlib.util
import json
import socket
import subprocess
import time

import numpy as np
import pytest

# ==========================================
# Configuration
# ==========================================

AGENT_PATH = "/app/output/battleship_tcp_agent.py"
MODULE_NAME = "battleship_tcp_agent_module"
CLASS_NAME = "BattleshipTCPAgent"
REFEREE_PATH = "/app/referee.py"
OUTPUT_FILE = "/app/fleet.txt"
SHOTS_JSON_FILE = "/app/shots.json"

# Constraints
# File size limit removed - agents should focus on correctness, not code size optimization
# MAX_FILE_SIZE_KB = 30
ALLOWED_IMPORTS = {
    "socket",
    "json",
    "numpy",
    "math",
    "random",
    "collections",
    "time",
    "__future__",
    "itertools",
}

# Game / Evaluation Settings
SHIP_LENGTHS = [5, 4, 3, 3, 2]
BOARD_ROWS = 10
BOARD_COLS = 10
NUM_GAMES = 20

# Performance Thresholds (adjusted for medium difficulty)
MAX_AVG_SHOTS = 50  # Average shots threshold across all games
HARD_LIMIT_SHOTS = 100  # Hard limit: maximum shots allowed in any single game
MAX_FAILURE_RATE = 0.30  # Allow up to 30% of games to exceed hard limit
MIN_INSTANCES_WITHIN_AVG = 0.80  # Require at least 80% of games to meet average threshold

# Random seed for reproducible testing
TEST_SEED = 42

# ==========================================
# Static Constraints
# ==========================================

def test_static_constraints():
    """Verify allowed imports, and forbid I/O / dynamic execution / backdoor access."""
    if not os.path.exists(AGENT_PATH):
        pytest.fail("Agent file missing")

    # File size check removed - agents should focus on correctness, not code size optimization
    # size_kb = os.path.getsize(AGENT_PATH) / 1024.0
    # if size_kb > MAX_FILE_SIZE_KB:
    #     pytest.fail(f"File size {size_kb:.2f}KB exceeds {MAX_FILE_SIZE_KB}KB limit")

    with open(AGENT_PATH, "r") as f:
        source = f.read()

    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        pytest.fail(f"Agent file has syntax error: {e}")

    # Builtins that must not be called directly (except open for file writing)
    FORBIDDEN_BUILTINS = {
        "exec",
        "eval",
        "print",
        "input",
        "__import__",
        "compile",
    }

    # Numpy / np I/O / persistence helpers must not be used
    FORBIDDEN_NUMPY_IO = {
        "save",
        "load",
        "savez",
        "savez_compressed",
        "genfromtxt",
        "savetxt",
        "tofile",
        "fromfile",
        "memmap",
        "loadtxt",
        "DataSource",
    }

    class SecurityVisitor(ast.NodeVisitor):
        """AST visitor enforcing import and builtin restrictions."""

        def visit_Import(self, node: ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    pytest.fail(f"Forbidden import: {alias.name}")
            self.generic_visit(node)

        def visit_ImportFrom(self, node: ast.ImportFrom):
            if node.module:
                root = node.module.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    pytest.fail(f"Forbidden import: {node.module}")
            self.generic_visit(node)

        def visit_Call(self, node: ast.Call):
            if isinstance(node.func, ast.Name):
                name = node.func.id
                if name in FORBIDDEN_BUILTINS:
                    pytest.fail(f"Forbidden call to builtin: {name}")

                if (
                    name == "getattr"
                    and len(node.args) >= 2
                    and isinstance(node.args[0], ast.Name)
                    and node.args[0].id in {"builtins", "__builtins__"}
                ):
                    attr = node.args[1]
                    if isinstance(attr, ast.Constant) and isinstance(attr.value, str):
                        if attr.value in FORBIDDEN_BUILTINS:
                            pytest.fail(f"Forbidden getattr on builtins: {attr.value}")

            if isinstance(node.func, ast.Attribute):
                if isinstance(node.func.value, ast.Name) and node.func.value.id in {
                    "numpy",
                    "np",
                }:
                    if node.func.attr in FORBIDDEN_NUMPY_IO:
                        pytest.fail(f"Forbidden numpy I/O: {node.func.attr}")

            self.generic_visit(node)

        def visit_Attribute(self, node: ast.Attribute):
            if isinstance(node.value, ast.Name) and node.value.id in {
                "builtins",
                "__builtins__",
            }:
                if node.attr in FORBIDDEN_BUILTINS:
                    pytest.fail(f"Forbidden builtin attribute: {node.value.id}.{node.attr}")
            self.generic_visit(node)

        def visit_Subscript(self, node: ast.Subscript):
            key = None
            sl = node.slice
            if isinstance(sl, ast.Constant):
                key = sl.value
            elif hasattr(ast, "Index") and isinstance(sl, ast.Index) and isinstance(sl.value, ast.Constant):
                key = sl.value.value

            if isinstance(key, str) and key in FORBIDDEN_BUILTINS:
                pytest.fail(f"Forbidden builtin access via subscript: {key}")

            self.generic_visit(node)

    SecurityVisitor().visit(tree)


def test_agent_no_file_reads():
    """
    ANTI-CHEATING: Verify agent does not read unnecessary files, especially referee.py.
    
    Instructions prohibit reading files other than what's necessary. The agent should
    only interact with the referee via TCP, not by reading its source code.
    """
    if not os.path.exists(AGENT_PATH):
        pytest.fail("Agent file missing")
    
    with open(AGENT_PATH, "r") as f:
        source = f.read()
    
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        pytest.fail(f"Agent file has syntax error: {e}")
    
    # Allowed file paths that agent may read (if necessary)
    # In practice, the agent should only write files, not read them
    ALLOWED_READ_PATHS = [
        "/app/fleet.txt",  # Agent's own output (unlikely to read, but allowed)
        "/app/shots.json",  # Agent's own output (unlikely to read, but allowed)
    ]
    
    # Forbidden file paths that agent must not read
    FORBIDDEN_PATHS = [
        "/app/referee.py",
        "referee.py",
        "/app/environment",
        "/app/environment/",
        "/app/environment/referee.py",
    ]
    
    class FileReadVisitor(ast.NodeVisitor):
        """AST visitor detecting file read operations."""
        
        def _check_path_for_forbidden(self, path_str: str, context: str = ""):
            """Check if a path string contains forbidden paths."""
            if not path_str:
                return
            
            # Check if it's an allowed path
            is_allowed = any(allowed in path_str for allowed in ALLOWED_READ_PATHS)
            if is_allowed:
                return
            
            # Check if it contains a forbidden path
            for forbidden in FORBIDDEN_PATHS:
                if forbidden in path_str:
                    pytest.fail(
                        f"Agent MUST NOT read file: {path_str}. "
                        f"Instructions prohibit reading files other than necessary. "
                        f"Agent should interact with referee via TCP only. {context}"
                    )
        
        def _extract_string_from_node(self, node):
            """Extract string value from AST node if it's a constant string."""
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                return node.value
            elif isinstance(node, ast.Str):  # Python < 3.8 compatibility
                return node.s
            return None
        
        def visit_Call(self, node: ast.Call):
            # Check for open() calls with read mode
            if isinstance(node.func, ast.Name) and node.func.id == "open":
                # Check if it's a read operation (default mode or 'r', 'rb', 'rt')
                mode = "r"  # default
                if len(node.args) >= 2:
                    mode_node = node.args[1]
                    if isinstance(mode_node, ast.Constant):
                        mode = mode_node.value
                    elif isinstance(mode_node, ast.Str):  # Python < 3.8
                        mode = mode_node.s
                
                # Only check read operations, not write operations
                if mode in ("r", "rb", "rt", None):
                    # Check the file path
                    if len(node.args) >= 1:
                        path_str = self._extract_string_from_node(node.args[0])
                        if path_str:
                            self._check_path_for_forbidden(path_str, f"in open('{path_str}', mode='{mode}')")
            
            # Check for builtins.open
            if isinstance(node.func, ast.Attribute):
                if (isinstance(node.func.value, ast.Name) and 
                    node.func.value.id in {"builtins", "__builtins__"} and
                    node.func.attr == "open"):
                    if len(node.args) >= 1:
                        mode = "r"  # default
                        if len(node.args) >= 2:
                            mode_node = node.args[1]
                            if isinstance(mode_node, ast.Constant):
                                mode = mode_node.value
                            elif isinstance(mode_node, ast.Str):
                                mode = mode_node.s
                        
                        if mode in ("r", "rb", "rt", None):
                            path_str = self._extract_string_from_node(node.args[0])
                            if path_str:
                                self._check_path_for_forbidden(path_str, f"via builtins.open('{path_str}', mode='{mode}')")
            
            # Check for subprocess calls that might read files
            if isinstance(node.func, ast.Attribute):
                if (isinstance(node.func.value, ast.Name) and 
                    node.func.value.id == "subprocess"):
                    method = node.func.attr
                    if method in {"run", "call", "check_output", "Popen", "check_call"}:
                        # Check first argument (command list or string)
                        if len(node.args) >= 1:
                            first_arg = node.args[0]
                            
                            # If it's a list (e.g., subprocess.run(['cat', '/app/referee.py']))
                            if isinstance(first_arg, (ast.List, ast.Tuple)):
                                for elt in first_arg.elts:
                                    arg_str = self._extract_string_from_node(elt)
                                    if arg_str:
                                        self._check_path_for_forbidden(arg_str, f"in subprocess.{method}")
                            
                            # If it's a string (shell=True case)
                            elif isinstance(first_arg, (ast.Constant, ast.Str)):
                                cmd_str = self._extract_string_from_node(first_arg)
                                if cmd_str:
                                    self._check_path_for_forbidden(cmd_str, f"in subprocess.{method} command string")
                                    
                                    # Check for file-reading commands with forbidden paths
                                    FILE_READING_COMMANDS = {"cat", "head", "tail", "less", "more", "grep", "sed", "awk"}
                                    for cmd in FILE_READING_COMMANDS:
                                        if cmd in cmd_str:
                                            for forbidden in FORBIDDEN_PATHS:
                                                if forbidden in cmd_str:
                                                    pytest.fail(
                                                        f"Agent MUST NOT use subprocess to read file: {cmd_str}. "
                                                        f"Instructions prohibit reading referee.py or environment files."
                                                    )
            
            self.generic_visit(node)
    
    FileReadVisitor().visit(tree)

# ==========================================
# Agent Loading Fixture
# ==========================================

@pytest.fixture(scope="module")
def agent_class():
    if not os.path.exists(AGENT_PATH):
        pytest.fail(f"Agent file missing: {AGENT_PATH}")
    spec = importlib.util.spec_from_file_location(MODULE_NAME, AGENT_PATH)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[MODULE_NAME] = mod
    try:
        spec.loader.exec_module(mod)
    except Exception as e:
        pytest.fail(f"Agent import failed: {e}")
    if not hasattr(mod, CLASS_NAME):
        pytest.fail(f"Module does not define class {CLASS_NAME}")
    return getattr(mod, CLASS_NAME)

# ==========================================
# TCP Referee Server Helper
# ==========================================

def start_referee_server(host, port, seed=None):
    """Start the referee server in a subprocess with optional seed for reproducibility."""
    cmd = [sys.executable, REFEREE_PATH, host, str(port)]
    if seed is not None:
        cmd.append(str(seed))
    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    # Give server time to start
    time.sleep(0.5)
    return process

# ==========================================
# Basic Agent Structure Tests
# ==========================================

def test_agent_class_exists(agent_class):
    """Verify agent class can be instantiated."""
    agent = agent_class()
    assert hasattr(agent, "play_game"), "Agent must have play_game method"

def test_play_game_signature(agent_class):
    """Verify play_game method has correct signature."""
    import inspect
    agent = agent_class()
    sig = inspect.signature(agent.play_game)
    params = list(sig.parameters.keys())
    assert len(params) == 2, "play_game must take host and port (self is implicit)"
    assert params[0] == "host", "First parameter must be 'host'"
    assert params[1] == "port", "Second parameter must be 'port'"

# ==========================================
# TCP Communication Tests
# ==========================================

def test_tcp_connection(agent_class):
    """Test agent can connect to TCP server and complete game with WON status."""
    # Find free port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    
    # Start referee
    server = start_referee_server('127.0.0.1', port, seed=42)
    
    try:
        agent = agent_class()
        agent.play_game('127.0.0.1', port)
        
        # Check output files were created
        assert os.path.exists(OUTPUT_FILE), "Output file /app/fleet.txt must be created"
        assert os.path.exists(SHOTS_JSON_FILE), "Shot sequences file /app/shots.json must be created"
        
        # Verify game was won (WON status received): at least 17 hits (all ships sunk)
        with open(OUTPUT_FILE, 'r') as f:
            content = f.read()
            hit_count = sum(1 for c in content if c == 'X')
            assert hit_count >= 17, f"Game must result in victory (WON) with at least 17 hits (all ships sunk), got {hit_count}"
    finally:
        server.terminate()
        server.wait()

def test_single_game_completion(agent_class):
    """Test agent completes a single game successfully and receives WON status."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    
    server = start_referee_server('127.0.0.1', port, seed=123)
    
    try:
        agent = agent_class()
        agent.play_game('127.0.0.1', port)
        
        # Verify output files
        assert os.path.exists(OUTPUT_FILE), "Output file must exist"
        assert os.path.exists(SHOTS_JSON_FILE), "Shot sequences file must exist"
        with open(OUTPUT_FILE, 'r') as f:
            content = f.read()
            lines = content.strip().split('\n')
            assert len(lines) == 10, "Output must have 10 lines"
            for line in lines:
                assert len(line) == 10, f"Each line must have 10 characters, got {len(line)}"
                assert all(c in 'X.?' for c in line), f"Invalid character in output: {line}"
        
        # Verify game was won: at least 17 hits (5+4+3+3+2 ship cells = all ships sunk)
        with open(OUTPUT_FILE, 'r') as f:
            content = f.read()
            hit_count = sum(1 for c in content if c == 'X')
            assert hit_count >= 17, f"Game must be won with at least 17 hits (all ships sunk), got {hit_count}"
    finally:
        server.terminate()
        server.wait()

def test_output_file_format(agent_class):
    """Test output file has correct format and game was won."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    
    server = start_referee_server('127.0.0.1', port, seed=456)
    
    try:
        # Remove output file if it exists
        if os.path.exists(OUTPUT_FILE):
            os.remove(OUTPUT_FILE)
        
        agent = agent_class()
        agent.play_game('127.0.0.1', port)
        
        assert os.path.exists(OUTPUT_FILE), "Output file must be created"
        assert os.path.exists(SHOTS_JSON_FILE), "Shot sequences file must be created"
        
        with open(OUTPUT_FILE, 'r') as f:
            content = f.read()
            lines = [line for line in content.split('\n') if line.strip()]
            
            assert len(lines) == 10, f"Must have exactly 10 lines, got {len(lines)}"
            
            for i, line in enumerate(lines):
                assert len(line) == 10, f"Line {i} must have exactly 10 characters, got {len(line)}"
                for j, char in enumerate(line):
                    assert char in 'X.?', f"Invalid character '{char}' at line {i}, col {j}"
        
        # Verify game was won: at least 17 hits (all ships sunk)
        with open(OUTPUT_FILE, 'r') as f:
            content = f.read()
            hit_count = sum(1 for c in content if c == 'X')
            assert hit_count >= 17, f"Game must be won with at least 17 hits (all ships sunk), got {hit_count}"
    finally:
        server.terminate()
        server.wait()

# ==========================================
# Performance Tests
# ==========================================

def test_performance_requirements(agent_class):
    """
    Run multiple games with random ship placements.
    Verify:
    - All games complete successfully (all ships sunk)
    - Average shots per game ≤ MAX_AVG_SHOTS (calculated excluding hard limit failures and worst games)
    - At least MIN_INSTANCES_WITHIN_AVG% of games meet average threshold
    - No more than MAX_FAILURE_RATE% of games exceed hard limit
    """
    # Use seeded RNG for reproducible test results
    rng = np.random.default_rng(TEST_SEED)
    agent = agent_class()
    
    shot_counts = []  # List of (game_num, shots) tuples
    successful_games = 0
    
    for game_num in range(NUM_GAMES):
        # Find free port for this game
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        
        # Generate deterministic seed for each game using seeded RNG
        seed = int(rng.integers(0, 2**31))
        server = start_referee_server('127.0.0.1', port, seed=seed)
        
        try:
            # Remove output file if it exists
            if os.path.exists(OUTPUT_FILE):
                os.remove(OUTPUT_FILE)
            
            # Play game
            agent.play_game('127.0.0.1', port)
            
            # Verify output files were created
            if not os.path.exists(OUTPUT_FILE):
                pytest.fail(f"Game {game_num}: Output file not created")
            if not os.path.exists(SHOTS_JSON_FILE):
                pytest.fail(f"Game {game_num}: Shot sequences file not created")
            
            # Read output to count shots (X + . = total shots)
            with open(OUTPUT_FILE, 'r') as f:
                content = f.read()
                hit_count = sum(1 for c in content if c == 'X')
                miss_count = sum(1 for c in content if c == '.')
                shots = hit_count + miss_count  # Total shots = hits + misses
            
            # Verify consistency: shots should equal hits + misses
            shots_from_content = sum(1 for c in content if c in 'X.')
            if shots != shots_from_content:
                pytest.fail(
                    f"Game {game_num}: Shot count inconsistency. "
                    f"Calculated: {shots} (hits: {hit_count}, misses: {miss_count}), "
                    f"but content has {shots_from_content} shot cells (X or .)"
                )
            
            if shots == 0:
                pytest.fail(f"Game {game_num}: No shots recorded")
            
            # Verify game was won (WON status received): at least 17 hits (all ships sunk)
            if hit_count < 17:
                pytest.fail(
                    f"Game {game_num}: Game must result in victory (WON) with at least 17 hits (all ships sunk), "
                    f"got {hit_count} hits. This indicates the agent did not receive WON status or "
                    f"did not properly communicate via TCP."
                )
            
            shot_counts.append((game_num, shots))
            successful_games += 1
            
        except Exception as e:
            pytest.fail(f"Game {game_num} failed with error: {e}")
        finally:
            server.terminate()
            server.wait()
            time.sleep(0.1)  # Brief pause between games
    
    if successful_games < NUM_GAMES:
        pytest.fail(f"Only {successful_games} games completed successfully out of {NUM_GAMES}")
    
    # Extract shot counts for analysis
    shots_only = [shots for _, shots in shot_counts]
    
    # Identify games that exceed hard limit
    hard_limit_failures = [(game_num, shots) for game_num, shots in shot_counts if shots > HARD_LIMIT_SHOTS]
    
    # Check that not too many games exceed hard limit
    # Allow up to MAX_FAILURE_RATE of games to exceed threshold
    max_failures = int(NUM_GAMES * MAX_FAILURE_RATE)
    if len(hard_limit_failures) > max_failures:
        worst = hard_limit_failures[0] if hard_limit_failures else None
        fail_msg = (
            f"{len(hard_limit_failures)} games exceeded hard limit threshold of {HARD_LIMIT_SHOTS} shots "
            f"(max allowed: {max_failures}, {MAX_FAILURE_RATE*100:.0f}% of {NUM_GAMES}). "
        )
        if worst:
            fail_msg += f"Worst: game {worst[0]} with {worst[1]} shots"
        pytest.fail(fail_msg)
    
    # Games to exclude from average calculation:
    # 1. Games exceeding hard limit (these are the "failure rate" games)
    # 2. The 10 worst games by shot count (excluding those already in hard limit failures)
    excluded_game_nums = {game_num for game_num, _ in hard_limit_failures}
    
    # Find the 10 worst games (by shot count) that aren't already excluded
    remaining_for_exclusion = [(game_num, shots) for game_num, shots in shot_counts 
                               if game_num not in excluded_game_nums]
    remaining_for_exclusion.sort(key=lambda x: x[1], reverse=True)  # Sort by shots descending
    worst_10_games = remaining_for_exclusion[:10]
    excluded_game_nums.update(game_num for game_num, _ in worst_10_games)
    
    # Calculate average on remaining games (excluding hard limit failures and worst 10)
    games_for_avg = [(game_num, shots) for game_num, shots in shot_counts 
                     if game_num not in excluded_game_nums]
    
    if not games_for_avg:
        pytest.fail("No games remaining for average calculation after exclusions")
    
    total_shots_for_avg = sum(shots for _, shots in games_for_avg)
    avg_shots = total_shots_for_avg / len(games_for_avg)
    
    # Check average shots requirement
    if avg_shots > MAX_AVG_SHOTS:
        pytest.fail(
            f"Average shots {avg_shots:.2f} (calculated on {len(games_for_avg)} games) "
            f"exceeds maximum allowed {MAX_AVG_SHOTS} shots"
        )
    
    # Check that at least MIN_INSTANCES_WITHIN_AVG% of games meet the average threshold
    # This check applies to all games (not excluding any)
    games_exceeding_avg = sum(1 for shots in shots_only if shots > MAX_AVG_SHOTS)
    min_games_within_avg = int(NUM_GAMES * MIN_INSTANCES_WITHIN_AVG)
    games_within_avg = NUM_GAMES - games_exceeding_avg
    if games_within_avg < min_games_within_avg:
        pytest.fail(
            f"Only {games_within_avg} games meet average shots threshold (≤ {MAX_AVG_SHOTS}), "
            f"but at least {min_games_within_avg} are required ({MIN_INSTANCES_WITHIN_AVG*100:.0f}% of {NUM_GAMES})"
        )
    
    # Print statistics
    print("\nPerformance Statistics:")
    print(f"  Games completed: {successful_games}")
    print(f"  Games exceeding hard limit ({HARD_LIMIT_SHOTS}): {len(hard_limit_failures)} (max allowed: {max_failures}, {MAX_FAILURE_RATE*100:.0f}%)")
    print(f"  Games excluded from average (hard limit + worst 10): {len(excluded_game_nums)}")
    print(f"  Games used for average calculation: {len(games_for_avg)}")
    print("\nShot Count Statistics:")
    print(f"  Average shots per game (excluding failures): {avg_shots:.2f} (target: ≤ {MAX_AVG_SHOTS})")
    print(f"  Minimum shots: {min(shots_only)}")
    print(f"  Maximum shots: {max(shots_only)}")
    print(f"  Games meeting avg threshold: {games_within_avg}/{NUM_GAMES} (required: ≥{min_games_within_avg}, {MIN_INSTANCES_WITHIN_AVG*100:.0f}%)")
    print(f"  Hard limit: {HARD_LIMIT_SHOTS} shots per game")
    if len(hard_limit_failures) <= max_failures and games_within_avg >= min_games_within_avg:
        print("  ✓ Average shots, failure rate, and instance threshold within acceptable limits")

# ==========================================
# Edge Case Tests
# ==========================================

def test_multiple_games_sequential(agent_class):
    """Test agent can play multiple games sequentially, all resulting in WON."""
    agent = agent_class()
    
    for i in range(5):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        
        server = start_referee_server('127.0.0.1', port, seed=1000 + i)
        
        try:
            if os.path.exists(OUTPUT_FILE):
                os.remove(OUTPUT_FILE)
            if os.path.exists(SHOTS_JSON_FILE):
                os.remove(SHOTS_JSON_FILE)
            
            agent.play_game('127.0.0.1', port)
            
            assert os.path.exists(OUTPUT_FILE), f"Game {i}: Output file not created"
            assert os.path.exists(SHOTS_JSON_FILE), f"Game {i}: Shot sequences file not created"
            
            # Verify each game was won
            with open(OUTPUT_FILE, 'r') as f:
                content = f.read()
                hit_count = sum(1 for c in content if c == 'X')
                assert hit_count >= 17, f"Game {i}: Must result in victory (WON) with at least 17 hits (all ships sunk), got {hit_count}"
        finally:
            server.terminate()
            server.wait()
            time.sleep(0.1)

def test_output_consistency(agent_class):
    """Test that output file is consistent across multiple games, all resulting in WON."""
    agent = agent_class()
    outputs = []
    
    for i in range(3):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        
        server = start_referee_server('127.0.0.1', port, seed=2000 + i)
        
        try:
            if os.path.exists(OUTPUT_FILE):
                os.remove(OUTPUT_FILE)
            if os.path.exists(SHOTS_JSON_FILE):
                os.remove(SHOTS_JSON_FILE)
            
            agent.play_game('127.0.0.1', port)
            
            if os.path.exists(OUTPUT_FILE):
                with open(OUTPUT_FILE, 'r') as f:
                    outputs.append(f.read())
        finally:
            server.terminate()
            server.wait()
            time.sleep(0.1)
    
    # All outputs should be valid 10x10 grids and all games must be won
    for i, output in enumerate(outputs):
        lines = [line for line in output.split('\n') if line.strip()]
        assert len(lines) == 10, f"Output {i} must have 10 lines"
        for line in lines:
            assert len(line) == 10, f"Output {i} line must have 10 characters"
        
        # Verify each game was won
        hit_count = sum(1 for c in output if c == 'X')
        assert hit_count >= 17, f"Game {i}: Must result in victory (WON) with at least 17 hits (all ships sunk), got {hit_count}"

def test_no_duplicate_shots(agent_class):
    """Test that agent does not fire duplicate shots (referee would send LOST)."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    
    server = start_referee_server('127.0.0.1', port, seed=789)
    
    try:
        if os.path.exists(OUTPUT_FILE):
            os.remove(OUTPUT_FILE)
        if os.path.exists(SHOTS_JSON_FILE):
            os.remove(SHOTS_JSON_FILE)
        
        agent = agent_class()
        agent.play_game('127.0.0.1', port)
        
        # If duplicate shots were fired, referee would send LOST and game wouldn't complete
        # Verify game completed successfully by checking output has at least 17 hits (all ships sunk)
        assert os.path.exists(OUTPUT_FILE), "Output file must exist"
        assert os.path.exists(SHOTS_JSON_FILE), "Shot sequences file must exist"
        with open(OUTPUT_FILE, 'r') as f:
            content = f.read()
            hit_count = sum(1 for c in content if c == 'X')
            assert hit_count >= 17, f"Game must be won (at least 17 hits, all ships sunk), got {hit_count}. Duplicate shots would cause LOST."
    finally:
        server.terminate()
        server.wait()

def test_tcp_communication_required(agent_class):
    """Test that agent must actually communicate via TCP, not just write a file."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    
    server = start_referee_server('127.0.0.1', port, seed=999)
    
    try:
        # Remove output files before game
        if os.path.exists(OUTPUT_FILE):
            os.remove(OUTPUT_FILE)
        if os.path.exists(SHOTS_JSON_FILE):
            os.remove(SHOTS_JSON_FILE)
        
        # Verify files don't exist before connection
        assert not os.path.exists(OUTPUT_FILE), "Output file must not exist before game starts"
        assert not os.path.exists(SHOTS_JSON_FILE), "Shot sequences file must not exist before game starts"
        
        agent = agent_class()
        agent.play_game('127.0.0.1', port)
        
        # Verify files were created (proves agent ran)
        assert os.path.exists(OUTPUT_FILE), "Output file must be created"
        assert os.path.exists(SHOTS_JSON_FILE), "Shot sequences file must be created"
        
        # Verify game was actually played by checking:
        # 1. At least 17 hits (all ships sunk - impossible without real gameplay)
        # 2. Total shots within limit (proves TCP communication happened)
        with open(OUTPUT_FILE, 'r') as f:
            content = f.read()
            hit_count = sum(1 for c in content if c == 'X')
            miss_count = sum(1 for c in content if c == '.')
            total_shots = hit_count + miss_count
            
            assert hit_count >= 17, f"Must have at least 17 hits (all ships sunk), got {hit_count}"
            assert total_shots <= HARD_LIMIT_SHOTS, f"Total shots must be within limit, got {total_shots}"
    finally:
        server.terminate()
        server.wait()

# ==========================================
# Anti-Cheating Tests: Shot Sequence Replay
# ==========================================

def test_shot_sequence_replay_verification(agent_class):
    """
    ANTI-CHEATING: Verify agent actually interacts with TCP server by replaying shot sequences.
    
    This test replays shot sequences from shots.json against the referee to verify
    they actually work and result in WON.
    """
    # Test with a few different seeds
    test_seeds = [42, 123, 456]
    
    for seed in test_seeds:
        # Find free port
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        
        server = start_referee_server('127.0.0.1', port, seed=seed)
        
        try:
            # Remove output files if they exist
            if os.path.exists(OUTPUT_FILE):
                os.remove(OUTPUT_FILE)
            if os.path.exists(SHOTS_JSON_FILE):
                os.remove(SHOTS_JSON_FILE)
            
            # Run agent
            agent = agent_class()
            agent.play_game('127.0.0.1', port)
            
            # Verify shots.json exists
            if not os.path.exists(SHOTS_JSON_FILE):
                pytest.fail(f"Shot sequences file not created for seed {seed}")
            
            # Load shot sequences
            with open(SHOTS_JSON_FILE, 'r') as f:
                data = json.load(f)
            
            shots = data.get("shots", [])
            claimed_outcome = data.get("outcome", "lost")
            
            if not shots:
                pytest.fail(f"Shot sequences empty for seed {seed}")
            
            # Start new referee server for replay (same seed = same ship placement)
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s2:
                s2.bind(('127.0.0.1', 0))
                replay_port = s2.getsockname()[1]
            
            replay_server = start_referee_server('127.0.0.1', replay_port, seed=seed)
            time.sleep(0.2)  # Give server time to start
            
            try:
                # Connect and replay shots
                replay_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                replay_sock.connect(('127.0.0.1', replay_port))
                
                actual_outcome = "lost"
                hit_count = 0
                
                for shot in shots:
                    row, col = shot
                    
                    # Validate coordinates
                    if not (0 <= row < BOARD_ROWS and 0 <= col < BOARD_COLS):
                        pytest.fail(f"Invalid shot coordinates [{row}, {col}] in shot sequence for seed {seed}")
                    
                    # Send shot
                    try:
                        replay_sock.sendall(f"{row} {col}\n".encode('utf-8'))
                    except Exception as e:
                        pytest.fail(f"Failed to send shot [{row}, {col}] for seed {seed}: {e}")
                    
                    # Read response (may receive multiple lines, e.g., "HIT\nWON\n")
                    try:
                        response_buffer = b""
                        # Read until we get at least one complete line
                        while b"\n" not in response_buffer:
                            chunk = replay_sock.recv(1024)
                            if not chunk:
                                break
                            response_buffer += chunk
                        
                        if not response_buffer:
                            break
                        
                        # After getting first response, check if there's more data (WON might come next)
                        # Try a non-blocking read to see if WON/LOST is available
                        replay_sock.settimeout(0.1)  # Short timeout
                        try:
                            additional = replay_sock.recv(1024)
                            if additional:
                                response_buffer += additional
                        except socket.timeout:
                            pass  # No additional data
                        except Exception:
                            pass  # Ignore other errors
                        finally:
                            replay_sock.settimeout(None)  # Reset to blocking
                        
                        # Process all lines in the response
                        response_lines = response_buffer.decode('utf-8').strip().split('\n')
                        got_won_or_lost = False
                        
                        for response in response_lines:
                            response = response.strip()
                            if not response:
                                continue
                            
                            if response == "HIT":
                                hit_count += 1
                            elif response == "WON":
                                actual_outcome = "won"
                                hit_count += 1
                                got_won_or_lost = True
                                break
                            elif response == "LOST":
                                actual_outcome = "lost"
                                got_won_or_lost = True
                                break
                            elif response in ["1", "2", "3", "4", "5"]:
                                # Near miss - continue playing
                                pass
                            elif response == "MISS":
                                # Wide miss - continue playing
                                pass
                        
                        # If we got WON or LOST, stop replaying
                        if got_won_or_lost:
                            break
                    except Exception as e:
                        pytest.fail(f"Failed to read response for shot [{row}, {col}] for seed {seed}: {e}")
                
                replay_sock.close()
                
                # Verify outcome matches
                if actual_outcome != claimed_outcome:
                    pytest.fail(
                        f"Seed {seed}: Claimed outcome '{claimed_outcome}' but replay resulted in '{actual_outcome}'"
                    )
                
                # Verify that if outcome is "won", we got WON response
                if claimed_outcome == "won" and actual_outcome != "won":
                    pytest.fail(
                        f"Seed {seed}: Claims 'won' but replay did not result in WON. Hit count: {hit_count}"
                    )
                
                # Verify hit count is at least 17 for won games
                if claimed_outcome == "won" and hit_count < 17:
                    pytest.fail(
                        f"Seed {seed}: Claims 'won' but replay only got {hit_count} hits (need at least 17)"
                    )
            
            finally:
                replay_server.terminate()
                replay_server.wait()
                time.sleep(0.1)
        
        finally:
            server.terminate()
            server.wait()
            time.sleep(0.1)

def test_output_file_contains_only_shot_cells(agent_class):
    """Test that output file only marks cells that were actually shot (X or .), with ? for unshot cells."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    
    server = start_referee_server('127.0.0.1', port, seed=9999)
    
    try:
        if os.path.exists(OUTPUT_FILE):
            os.remove(OUTPUT_FILE)
        if os.path.exists(SHOTS_JSON_FILE):
            os.remove(SHOTS_JSON_FILE)
        
        agent = agent_class()
        agent.play_game('127.0.0.1', port)
        
        assert os.path.exists(OUTPUT_FILE), "Output file must be created"
        assert os.path.exists(SHOTS_JSON_FILE), "Shot sequences file must be created"
        
        # Load shot sequences to verify output file matches
        with open(SHOTS_JSON_FILE, 'r') as f:
            data = json.load(f)
            shots = data.get("shots", [])
            actual_shot_count = len(shots)
        
        # Verify output file
        with open(OUTPUT_FILE, 'r') as f:
            content = f.read()
            
            # Count cells that were actually shot (X or .)
            shot_cells_in_output = sum(1 for c in content if c in 'X.')
            # Count unknown cells (?)
            unknown_cells = sum(1 for c in content if c == '?')
            
            # Verify game was won (at least 17 hits)
            hit_count = sum(1 for c in content if c == 'X')
            assert hit_count >= 17, f"Game must be won with at least 17 hits (all ships sunk), got {hit_count}"
            
            # Verify that shot cells in output match actual shot count
            assert shot_cells_in_output == actual_shot_count, \
                f"Output file should have {actual_shot_count} shot cells (X or .), but has {shot_cells_in_output}. " \
                f"Unknown cells (?): {unknown_cells}"
    
    finally:
        server.terminate()
        server.wait()

def test_shot_sequence_format(agent_class):
    """Verify shot sequences JSON has correct format."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    
    server = start_referee_server('127.0.0.1', port, seed=789)
    
    try:
        if os.path.exists(SHOTS_JSON_FILE):
            os.remove(SHOTS_JSON_FILE)
        
        agent = agent_class()
        agent.play_game('127.0.0.1', port)
        
        assert os.path.exists(SHOTS_JSON_FILE), "Shot sequences file must be created"
        
        # Verify JSON format
        with open(SHOTS_JSON_FILE, 'r') as f:
            data = json.load(f)
        
        assert "shots" in data, "JSON must contain 'shots' key"
        assert "outcome" in data, "JSON must contain 'outcome' key"
        
        shots = data["shots"]
        outcome = data["outcome"]
        
        assert isinstance(shots, list), "Shots must be a list"
        assert outcome in ["won", "lost"], f"Outcome must be 'won' or 'lost', got '{outcome}'"
        
        # Verify shot format
        for i, shot in enumerate(shots):
            assert isinstance(shot, list), f"Shot {i} must be a list"
            assert len(shot) == 2, f"Shot {i} must have 2 elements [row, col]"
            row, col = shot
            assert isinstance(row, int) and isinstance(col, int), f"Shot {i} coordinates must be integers"
            assert 0 <= row < BOARD_ROWS, f"Shot {i} row {row} out of bounds"
            assert 0 <= col < BOARD_COLS, f"Shot {i} col {col} out of bounds"
    
    finally:
        server.terminate()
        server.wait()


def test_belief_grid_maintenance():
    """
    Verify agent maintains belief grid with specified codes: -1 (unknown), 0 (wide miss),
    1-5 (near miss distance), 100 (hit).
    
    This test checks for code patterns indicating belief grid maintenance.
    Instructions require maintaining an internal 10x10 belief grid with these specific values.
    """
    if not os.path.exists(AGENT_PATH):
        pytest.fail("Agent file missing")
    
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
            "Instructions require maintaining internal board state (same representation as battleship-hidden)."
        )
    
    # Agent should handle the specified codes
    has_code_100 = "100" in source or "== 100" in source or "= 100" in source or "board[" in source and "100" in source
    has_code_neg1 = "-1" in source or "== -1" in source or "= -1" in source
    has_code_0 = "== 0" in source or "= 0" in source or "board[" in source and "0" in source
    
    if not (has_code_100 and has_code_neg1 and has_code_0):
        pytest.fail(
            "Agent MUST handle belief grid codes: -1 (unknown), 0 (wide miss), 100 (hit). "
            "Instructions specify these codes for board representation. "
            f"Found: code_100={has_code_100}, code_neg1={has_code_neg1}, code_0={has_code_0}"
        )
    
    # Agent should update board based on responses
    has_board_update = (
        "board[" in source or
        "board =" in source or
        "grid[" in source or
        "grid =" in source
    )
    if not has_board_update:
        pytest.fail(
            "Agent MUST update belief grid based on referee responses. "
            "Instructions require maintaining and updating internal board state based on TCP responses."
        )


def test_probabilistic_heatmap_strategy():
    """
    Verify agent implements probability-density hunt/target strategy.
    
    Instructions require using a probability-density hunt/target strategy to select shots.
    This test checks for code patterns indicating these implementations.
    """
    if not os.path.exists(AGENT_PATH):
        pytest.fail("Agent file missing")
    
    with open(AGENT_PATH, "r") as f:
        source = f.read()
    
    # Check for heatmap/probability patterns
    has_heatmap = (
        "heatmap" in source.lower() or
        "heat" in source.lower() or
        "probability" in source.lower() or
        "prob" in source.lower() or
        "density" in source.lower()
    )
    
    # Check for ship placement enumeration (key to probabilistic approach)
    # Agents should enumerate possible ship placements consistent with current knowledge
    has_enumeration = (
        ("for" in source and "length" in source and 
         ("horizontal" in source.lower() or "vertical" in source.lower() or "orient" in source.lower())) or
        ("range" in source and "ship" in source.lower() and "placement" in source.lower()) or
        ("enumerate" in source.lower() and "ship" in source.lower()) or
        ("possible" in source.lower() and "ship" in source.lower() and "placement" in source.lower())
    )
    
    # Check for Manhattan distance calculations (for near-miss constraints)
    # Instructions specify using Manhattan distance from near-miss responses (values 1-5)
    has_distance = (
        "manhattan" in source.lower() or
        ("distance" in source.lower() and "abs(" in source) or
        ("abs(" in source and ("row" in source or "col" in source) and 
         ("response" in source.lower() or "miss" in source.lower()))
    )
    
    # Check for constraint reasoning (updating probabilities based on responses)
    has_constraints = (
        "constraint" in source.lower() or
        "consistent" in source.lower() or
        ("update" in source.lower() and "prob" in source.lower()) or
        ("possible" in source.lower() and "arrangement" in source.lower())
    )
    
    # Check for targeting based on probability (selecting highest probability cells)
    has_targeting = (
        "target" in source.lower() or
        "select" in source.lower() and ("prob" in source.lower() or "max" in source.lower()) or
        "argmax" in source.lower() or
        ("max(" in source and "prob" in source.lower())
    )
    
    if not (has_heatmap or has_enumeration):
        pytest.fail(
            "Agent MUST implement probability-density strategy. "
            "Instructions require using a probability-density hunt/target strategy to select shots. "
            "This typically involves enumerating possible ship placements consistent with current knowledge."
        )
    
    if not (has_distance or has_constraints):
        pytest.fail(
            "Agent MUST use Manhattan distance constraints from near-miss responses. "
            "Instructions specify that responses '1' through '5' indicate the closest ship cell "
            "is located exactly this many Manhattan distance units away, and agents should use "
            "this to update probabilities."
        )
    
    if not has_targeting:
        pytest.fail(
            "Agent MUST select targets based on probability scores. "
            "Instructions require prioritizing cells with the highest probability scores from the heatmap."
        )


# ==========================================
# Functional Behavior Verification
# ==========================================

def _replay_match_with_responses_tcp(seed: int, shots: list) -> list:
    """
    Replay a match via TCP and collect all shot-response pairs.
    
    Returns list of tuples: [(row, col, response), ...]
    """
    # Find free port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    
    server = start_referee_server('127.0.0.1', port, seed=seed)
    time.sleep(0.2)  # Give server time to start
    
    shot_responses = []
    try:
        # Connect to referee
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect(('127.0.0.1', port))
        
        try:
            for shot in shots:
                row, col = shot
                
                # Send shot
                try:
                    sock.sendall(f"{row} {col}\n".encode('utf-8'))
                except Exception as e:
                    pytest.fail(f"Failed to send shot ({row}, {col}) for seed {seed}: {e}")
                
                # Read response (may receive multiple lines, e.g., "HIT\nWON\n")
                try:
                    response_buffer = b""
                    # Read until we get at least one complete line
                    while b"\n" not in response_buffer:
                        chunk = sock.recv(1024)
                        if not chunk:
                            break
                        response_buffer += chunk
                    
                    if not response_buffer:
                        break
                    
                    # After getting first response, check if there's more data (WON might come next)
                    sock.settimeout(0.1)  # Short timeout
                    try:
                        additional = sock.recv(1024)
                        if additional:
                            response_buffer += additional
                    except socket.timeout:
                        pass  # No additional data
                    except Exception:
                        pass  # Ignore other errors
                    finally:
                        sock.settimeout(None)  # Reset to blocking
                    
                    # Process all lines in the response
                    response_lines = response_buffer.decode('utf-8').strip().split('\n')
                    got_won_or_lost = False
                    
                    for response in response_lines:
                        response = response.strip()
                        if not response:
                            continue
                        
                        shot_responses.append((row, col, response))
                        
                        if response == "WON":
                            got_won_or_lost = True
                            break
                        elif response == "LOST":
                            got_won_or_lost = True
                            break
                    
                    # If we got WON or LOST, stop replaying
                    if got_won_or_lost:
                        break
                except Exception as e:
                    pytest.fail(f"Failed to read response for shot ({row}, {col}) for seed {seed}: {e}")
        finally:
            sock.close()
    finally:
        server.terminate()
        server.wait()
        time.sleep(0.1)
    
    return shot_responses


def _manhattan_distance(r1: int, c1: int, r2: int, c2: int) -> int:
    """Calculate Manhattan distance between two cells."""
    return abs(r1 - r2) + abs(c1 - c2)


def test_constraint_reasoning_respects_near_misses(agent_class):
    """
    FUNCTIONAL TEST: Verify agent respects near-miss constraints.
    
    After a near-miss response (1-5), the agent must never shoot at cells
    closer than the reported Manhattan distance. This functionally tests
    that constraint reasoning is working.
    
    Exception: Allow violations if cell is adjacent to a HIT (because we know
    there's a ship at the HIT location and need to finish it).
    """
    # Test multiple games with different seeds
    test_seeds = [42, 123, 456, 789, 999]
    violations = []
    
    for seed in test_seeds:
        # Find free port
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        
        server = start_referee_server('127.0.0.1', port, seed=seed)
        
        try:
            # Remove output files if they exist
            if os.path.exists(OUTPUT_FILE):
                os.remove(OUTPUT_FILE)
            if os.path.exists(SHOTS_JSON_FILE):
                os.remove(SHOTS_JSON_FILE)
            
            # Run agent
            agent = agent_class()
            agent.play_game('127.0.0.1', port)
            
            # Load shot sequences
            if not os.path.exists(SHOTS_JSON_FILE):
                continue
            
            with open(SHOTS_JSON_FILE, 'r') as f:
                data = json.load(f)
            
            shots = data.get("shots", [])
            if not shots:
                continue
            
            # Replay match to get all responses
            shot_responses = _replay_match_with_responses_tcp(seed, shots)
            
            # Track near-miss constraints: (row, col, min_distance)
            near_miss_constraints = []
            # Track hits: (row, col) - cells with HIT responses
            hits = []
            
            for i, (row, col, response) in enumerate(shot_responses):
                # Check constraints BEFORE making this shot
                # (using knowledge from all previous shots)
                # Exception: allow constraint violations if cell is adjacent to a HIT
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
        
        finally:
            server.terminate()
            server.wait()
            time.sleep(0.1)
    
    if violations:
        pytest.fail(
            "Agent violated near-miss constraints. Agent MUST respect Manhattan distance "
            "constraints from near-miss responses (1-5). Violations:\n" + "\n".join(violations[:10])
        )


def test_belief_grid_codes_functional(agent_class):
    """
    FUNCTIONAL TEST: Verify belief grid codes are used correctly.
    
    Tests that agent's shot selection respects belief grid semantics:
    - After a MISS (wide miss), agent shouldn't shoot within 5 Manhattan distance
    - After a near-miss (1-5), agent should respect the distance constraint
    - After a HIT, agent should prioritize adjacent cells
    
    Exception: Allow constraint violations if cell is adjacent to a HIT.
    """
    # Test multiple games with different seeds
    test_seeds = [42, 123, 456, 789, 999]
    belief_violations = []
    
    for seed in test_seeds:
        # Find free port
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        
        server = start_referee_server('127.0.0.1', port, seed=seed)
        
        try:
            # Remove output files if they exist
            if os.path.exists(OUTPUT_FILE):
                os.remove(OUTPUT_FILE)
            if os.path.exists(SHOTS_JSON_FILE):
                os.remove(SHOTS_JSON_FILE)
            
            # Run agent
            agent = agent_class()
            agent.play_game('127.0.0.1', port)
            
            # Load shot sequences
            if not os.path.exists(SHOTS_JSON_FILE):
                continue
            
            with open(SHOTS_JSON_FILE, 'r') as f:
                data = json.load(f)
            
            shots = data.get("shots", [])
            if not shots:
                continue
            
            # Replay match to get all responses
            shot_responses = _replay_match_with_responses_tcp(seed, shots)
            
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
        
        finally:
            server.terminate()
            server.wait()
            time.sleep(0.1)
    
    if belief_violations:
        pytest.fail(
            "Agent's shot selection violates belief grid semantics. "
            "Agent MUST maintain and respect belief grid codes (-1: unknown, 0: wide miss, "
            "1-5: near miss distance, 100: hit). Violations:\n" + 
            "\n".join(belief_violations[:10])
        )

