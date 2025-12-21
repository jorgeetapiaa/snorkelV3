import os
import sys
import ast
import importlib.util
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

# Constraints
MAX_FILE_SIZE_KB = 30
ALLOWED_IMPORTS = {
    "socket",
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
NUM_GAMES = 100
MAX_AVG_SHOTS = 35
MAX_SHOTS_PER_GAME = 120

# Random seed for reproducible testing
TEST_SEED = 42

# ==========================================
# Static Constraints
# ==========================================

def test_static_constraints():
    """Verify file size, allowed imports, and forbid I/O / dynamic execution / backdoor access."""
    if not os.path.exists(AGENT_PATH):
        pytest.fail("Agent file missing")

    size_kb = os.path.getsize(AGENT_PATH) / 1024.0
    if size_kb > MAX_FILE_SIZE_KB:
        pytest.fail(f"File size {size_kb:.2f}KB exceeds {MAX_FILE_SIZE_KB}KB limit")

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
        
        # Check output file was created
        assert os.path.exists(OUTPUT_FILE), "Output file /app/fleet.txt must be created"
        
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
        
        # Verify output file
        assert os.path.exists(OUTPUT_FILE), "Output file must exist"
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
    - Average shots ≤ 35 across all games
    - All games complete successfully (all ships sunk)
    - No game exceeds 120 shots
    """
    # Use seeded RNG for reproducible test results
    rng = np.random.default_rng(TEST_SEED)
    agent = agent_class()
    
    total_shots = 0
    shot_counts = []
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
            
            # Verify output file was created
            if not os.path.exists(OUTPUT_FILE):
                pytest.fail(f"Game {game_num}: Output file not created")
            
            # Read output to count shots (X + . = total shots)
            with open(OUTPUT_FILE, 'r') as f:
                content = f.read()
                shots = sum(1 for c in content if c in 'X.')
                hit_count = sum(1 for c in content if c == 'X')
                miss_count = sum(1 for c in content if c == '.')
            
            if shots > MAX_SHOTS_PER_GAME:
                pytest.fail(f"Game {game_num}: Exceeded {MAX_SHOTS_PER_GAME} shot limit with {shots} shots")
            
            if shots == 0:
                pytest.fail(f"Game {game_num}: No shots recorded")
            
                # Verify game was won (WON status received): at least 17 hits (all ships sunk)
                if hit_count < 17:
                    pytest.fail(
                        f"Game {game_num}: Game must result in victory (WON) with at least 17 hits (all ships sunk), "
                        f"got {hit_count} hits. This indicates the agent did not receive WON status or "
                        f"did not properly communicate via TCP."
                    )
            
            # Verify TCP communication happened (must have misses, not just hits)
            if miss_count == 0:
                pytest.fail(
                    f"Game {game_num}: Must have misses (proves TCP communication occurred). "
                    f"Agent may have bypassed gameplay by writing file directly."
                )
            
            total_shots += shots
            shot_counts.append(shots)
            successful_games += 1
            
        except Exception as e:
            pytest.fail(f"Game {game_num} failed with error: {e}")
        finally:
            server.terminate()
            server.wait()
            time.sleep(0.1)  # Brief pause between games
    
    if successful_games < NUM_GAMES:
        pytest.fail(f"Only {successful_games} games completed successfully out of {NUM_GAMES}")
    
    # Calculate statistics
    avg_shots = total_shots / successful_games
    
    print("\nPerformance Statistics:")
    print(f"  Games completed: {successful_games}")
    print(f"  Average shots per game: {avg_shots:.2f}")
    print(f"  Minimum shots: {min(shot_counts)}")
    print(f"  Maximum shots: {max(shot_counts)}")
    
    # Verify average shots requirement
    if avg_shots > MAX_AVG_SHOTS:
        pytest.fail(
            f"Average shots {avg_shots:.2f} exceeds maximum allowed {MAX_AVG_SHOTS} shots"
        )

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
            
            agent.play_game('127.0.0.1', port)
            
            assert os.path.exists(OUTPUT_FILE), f"Game {i}: Output file not created"
            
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
        
        agent = agent_class()
        agent.play_game('127.0.0.1', port)
        
        # If duplicate shots were fired, referee would send LOST and game wouldn't complete
        # Verify game completed successfully by checking output has at least 17 hits (all ships sunk)
        assert os.path.exists(OUTPUT_FILE), "Output file must exist"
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
        # Remove output file before game
        if os.path.exists(OUTPUT_FILE):
            os.remove(OUTPUT_FILE)
        
        # Verify file doesn't exist before connection
        assert not os.path.exists(OUTPUT_FILE), "Output file must not exist before game starts"
        
        agent = agent_class()
        agent.play_game('127.0.0.1', port)
        
        # Verify file was created (proves agent ran)
        assert os.path.exists(OUTPUT_FILE), "Output file must be created"
        
        # Verify game was actually played by checking:
        # 1. At least 17 hits (all ships sunk - impossible without real gameplay)
        # 2. File contains both hits and misses (proves TCP communication happened)
        with open(OUTPUT_FILE, 'r') as f:
            content = f.read()
            hit_count = sum(1 for c in content if c == 'X')
            miss_count = sum(1 for c in content if c == '.')
            
            assert hit_count >= 17, f"Must have at least 17 hits (all ships sunk), got {hit_count}"
            assert miss_count > 0, "Must have misses (proves TCP communication and real gameplay)"
            assert hit_count + miss_count <= MAX_SHOTS_PER_GAME, "Total shots must be within limit"
    finally:
        server.terminate()
        server.wait()

