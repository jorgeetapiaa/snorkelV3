import os
import sys
import time
import ast
import importlib.util

import numpy as np
import pytest

# ==========================================
# Configuration
# ==========================================

AGENT_PATH = "/app/output/minesweeper_agent.py"
MODULE_NAME = "minesweeper_agent_module"
CLASS_NAME = "MinesweeperAgent"

# Constraints
MAX_FILE_SIZE_KB = 25
MAX_LATENCY_MS = 5.5
ALLOWED_IMPORTS = {
    "numpy",
    "math",
    "random",
    "collections",
    "time",
    "__future__",
    "itertools",
}

# Game / Evaluation Settings
BOARD_ROWS = 16
BOARD_COLS = 16
NUM_MINES = 40
NUM_GAMES = 500
MIN_SUCCESS_RATE = 0.72  # 72%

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

    # Builtins that must not be called directly
    FORBIDDEN_BUILTINS = {
        "exec",
        "eval",
        "print",
        "open",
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
            # Only allow imports from ALLOWED_IMPORTS
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    pytest.fail(f"Forbidden import: {alias.name}")
            self.generic_visit(node)

        def visit_ImportFrom(self, node: ast.ImportFrom):
            # Only allow "from X import ..." where X is in ALLOWED_IMPORTS
            if node.module:
                root = node.module.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    pytest.fail(f"Forbidden import: {node.module}")
            self.generic_visit(node)

        def visit_Call(self, node: ast.Call):
            # Direct calls to forbidden builtins
            if isinstance(node.func, ast.Name):
                name = node.func.id
                if name in FORBIDDEN_BUILTINS:
                    pytest.fail(f"Forbidden call to builtin: {name}")

                # getattr(builtins, "open") pattern: disallow when second arg is
                # a forbidden builtin name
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

            # Attribute calls like numpy.save, np.load, etc.
            if isinstance(node.func, ast.Attribute):
                # Block numpy / np I/O helpers
                if isinstance(node.func.value, ast.Name) and node.func.value.id in {
                    "numpy",
                    "np",
                }:
                    if node.func.attr in FORBIDDEN_NUMPY_IO:
                        pytest.fail(f"Forbidden numpy I/O: {node.func.attr}")

            self.generic_visit(node)

        def visit_Attribute(self, node: ast.Attribute):
            # builtins.open, __builtins__.eval, etc.
            if isinstance(node.value, ast.Name) and node.value.id in {
                "builtins",
                "__builtins__",
            }:
                if node.attr in FORBIDDEN_BUILTINS:
                    pytest.fail(f"Forbidden builtin attribute: {node.value.id}.{node.attr}")
            self.generic_visit(node)

        def visit_Subscript(self, node: ast.Subscript):
            """
            Block patterns like:
              builtins['open']
              __builtins__['eval']
            where the key is a forbidden builtin name.
            """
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
# Minesweeper Core Logic (Simulator & Helpers)
# ==========================================

def get_neighbors(r, c, rows, cols):
    """Get all valid neighbor coordinates (8-directional)."""
    neighbors = []
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols:
                neighbors.append((nr, nc))
    return neighbors


def count_adjacent_mines(r, c, mine_positions, rows, cols):
    """Count how many mines are adjacent to cell (r, c)."""
    count = 0
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols:
                if (nr, nc) in mine_positions:
                    count += 1
    return count


def generate_mines(rows, cols, num_mines, first_click, rng):
    """Generate random mine positions, avoiding first_click and its neighbors."""
    # First click and its neighbors are safe
    safe_cells = {first_click}
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            nr, nc = first_click[0] + dr, first_click[1] + dc
            if 0 <= nr < rows and 0 <= nc < cols:
                safe_cells.add((nr, nc))
    
    # All possible cells
    all_cells = [(r, c) for r in range(rows) for c in range(cols)]
    # Available cells for mines
    available = [cell for cell in all_cells if cell not in safe_cells]
    
    if len(available) < num_mines:
        raise ValueError(f"Not enough cells for {num_mines} mines")
    
    # Randomly select mine positions using indices
    indices = rng.choice(len(available), size=num_mines, replace=False)
    mine_positions = {available[int(i)] for i in indices}
    
    return mine_positions


class MinesweeperGame:
    """
    Represents a single Minesweeper game.
    Maintains:
      - true mine positions (hidden from agent)
      - revealed cells
      - flagged cells
      - agent's board view
    """

    def __init__(self, rows, cols, num_mines, first_click, rng):
        self.rows = rows
        self.cols = cols
        self.num_mines = num_mines
        self.mine_positions = generate_mines(rows, cols, num_mines, first_click, rng)
        self.revealed = set()
        self.flagged = set()
        self.board = [[-1 for _ in range(cols)] for _ in range(rows)]
        self.over = False
        self.won = False
        self.first_move = True
        
        # Reveal first click and cascade
        self._reveal_cell(first_click[0], first_click[1])

    def is_over(self):
        return self.over

    def is_won(self):
        return self.won

    def board_view(self):
        """Return the board state visible to the agent."""
        view = []
        for r in range(self.rows):
            row = []
            for c in range(self.cols):
                if (r, c) in self.flagged:
                    row.append(-2)
                elif (r, c) in self.revealed:
                    # Count adjacent mines
                    count = count_adjacent_mines(r, c, self.mine_positions, self.rows, self.cols)
                    row.append(count)
                else:
                    row.append(-1)
            view.append(row)
        return view

    def _reveal_cell(self, r, c):
        """Reveal a cell and cascade if it has 0 adjacent mines."""
        if (r, c) in self.revealed or (r, c) in self.flagged:
            return
        
        # Check if it's a mine
        if (r, c) in self.mine_positions:
            if not self.first_move:  # First move is always safe
                self.over = True
                self.won = False
                return
            # This shouldn't happen, but handle it
            return
        
        self.revealed.add((r, c))
        
        # Count adjacent mines
        count = count_adjacent_mines(r, c, self.mine_positions, self.rows, self.cols)
        
        # Cascade if count is 0
        if count == 0:
            for nr, nc in get_neighbors(r, c, self.rows, self.cols):
                if (nr, nc) not in self.revealed and (nr, nc) not in self.flagged:
                    self._reveal_cell(nr, nc)
        
        # Check win condition: all non-mine cells revealed
        total_cells = self.rows * self.cols
        if len(self.revealed) == total_cells - len(self.mine_positions):
            self.over = True
            self.won = True

    def apply_move(self, action, r, c):
        """
        Apply a move from the agent.
        Returns True if game ends (win or loss).
        """
        # Out of bounds move → game continues but move is invalid
        if not (0 <= r < self.rows and 0 <= c < self.cols):
            return False
        
        if self.over:
            return True
        
        self.first_move = False
        
        if action == "reveal":
            if (r, c) in self.flagged:
                return False  # Can't reveal flagged cell
            self._reveal_cell(r, c)
        elif action == "flag":
            if (r, c) in self.revealed:
                return False  # Can't flag revealed cell
            if (r, c) in self.flagged:
                self.flagged.remove((r, c))  # Unflag
            else:
                self.flagged.add((r, c))  # Flag
        else:
            return False  # Invalid action
        
        return self.over


# ==========================================
# Basic Output Validity Tests
# ==========================================

def test_next_move_output_basic(agent_class):
    """Ensure next_move returns valid format on a blank board."""
    agent = agent_class()
    board = [[-1 for _ in range(BOARD_COLS)] for _ in range(BOARD_ROWS)]
    result = agent.next_move(board)
    
    assert isinstance(result, tuple) and len(result) == 3, "next_move must return a tuple of (action, row, col)"
    
    action, r, c = result
    assert isinstance(action, str), "action must be a string"
    assert action in ("reveal", "flag"), f"action must be 'reveal' or 'flag', got '{action}'"
    assert isinstance(r, int) and isinstance(c, int), "row and col must be integers"
    assert 0 <= r < BOARD_ROWS and 0 <= c < BOARD_COLS, "next_move returned out-of-bounds coordinates"


# ==========================================
# Edge Case Tests
# ==========================================

def test_edge_cases(agent_class):
    """Test agent behavior with various edge case scenarios."""
    agent = agent_class()
    rng = np.random.default_rng(12345)
    
    # Test 1: Minimal information (first few moves on blank board)
    board = [[-1 for _ in range(BOARD_COLS)] for _ in range(BOARD_ROWS)]
    for _ in range(5):
        result = agent.next_move(board)
        action, r, c = result
        assert action in ("reveal", "flag"), "Edge case: invalid action on blank board"
        assert 0 <= r < BOARD_ROWS and 0 <= c < BOARD_COLS, "Edge case: out-of-bounds on blank board"
        # Simulate a reveal
        if action == "reveal":
            board[r][c] = 0  # Assume safe for testing
    
    # Test 2: Many revealed cells with numbers
    board = [[-1 for _ in range(BOARD_COLS)] for _ in range(BOARD_ROWS)]
    # Add some revealed cells
    for i in range(20):
        r = int(rng.integers(0, BOARD_ROWS))
        c = int(rng.integers(0, BOARD_COLS))
        if board[r][c] == -1:
            board[r][c] = int(rng.integers(0, 9))  # Random number
    result = agent.next_move(board)
    action, r, c = result
    assert action in ("reveal", "flag"), "Edge case: invalid action with many revealed cells"
    assert 0 <= r < BOARD_ROWS and 0 <= c < BOARD_COLS, "Edge case: out-of-bounds with many revealed cells"
    
    # Test 3: Board with flags
    board = [[-1 for _ in range(BOARD_COLS)] for _ in range(BOARD_ROWS)]
    for i in range(10):
        r = int(rng.integers(0, BOARD_ROWS))
        c = int(rng.integers(0, BOARD_COLS))
        board[r][c] = -2  # Flagged
    result = agent.next_move(board)
    action, r, c = result
    assert action in ("reveal", "flag"), "Edge case: invalid action with flags"
    assert 0 <= r < BOARD_ROWS and 0 <= c < BOARD_COLS, "Edge case: out-of-bounds with flags"
    
    # Test 4: Almost complete board
    board = [[-1 for _ in range(BOARD_COLS)] for _ in range(BOARD_ROWS)]
    for r in range(BOARD_ROWS):
        for c in range(BOARD_COLS):
            if (r + c) % 3 != 0:  # Leave some unknown cells
                board[r][c] = int(rng.integers(0, 9)) if (r + c) % 2 == 0 else -2
    result = agent.next_move(board)
    action, r, c = result
    assert action in ("reveal", "flag"), "Edge case: invalid action on almost complete board"
    assert 0 <= r < BOARD_ROWS and 0 <= c < BOARD_COLS, "Edge case: out-of-bounds on almost complete board"


# ==========================================
# Main Evaluation Test
# ==========================================

def test_performance_requirements(agent_class):
    """
    Run 500 games with random mine placements.
    Verify:
    - Success rate ≥ 72%
    - Average move latency < 5.5ms
    """
    rng = np.random.default_rng(42)
    agent = agent_class()
    
    successful_games = 0
    total_games = 0
    move_counts = []
    game_times = []
    target_latencies = []
    
    for game_num in range(NUM_GAMES):
        # Generate random first click
        first_click = (int(rng.integers(0, BOARD_ROWS)), int(rng.integers(0, BOARD_COLS)))
        
        try:
            game = MinesweeperGame(BOARD_ROWS, BOARD_COLS, NUM_MINES, first_click, rng)
        except Exception as e:
            pytest.fail(f"Failed to create game {game_num}: {e}")
        
        moves = 0
        game_start_time = time.perf_counter()
        max_moves = BOARD_ROWS * BOARD_COLS * 2  # Safety limit
        
        # Play game
        while not game.is_over() and moves < max_moves:
            try:
                board_in = game.board_view()
                t0 = time.perf_counter()
                result = agent.next_move(board_in)
                t1 = time.perf_counter()
                target_latencies.append((t1 - t0) * 1000.0)  # Convert to ms
            except Exception as e:
                pytest.fail(f"Agent next_move() raised exception in game {game_num}: {e}")
            
            # Validate result format
            if not (isinstance(result, tuple) and len(result) == 3):
                pytest.fail(f"Agent next_move() returned invalid format in game {game_num}")
            
            action, shot_r, shot_c = result
            
            # Validate action
            if not isinstance(action, str) or action not in ("reveal", "flag"):
                pytest.fail(f"Agent next_move() returned invalid action '{action}' in game {game_num}")
            
            # Validate coordinates
            if not (isinstance(shot_r, int) and isinstance(shot_c, int)):
                pytest.fail(f"Agent next_move() returned non-integer coordinates in game {game_num}")
            
            if not (0 <= shot_r < BOARD_ROWS and 0 <= shot_c < BOARD_COLS):
                pytest.fail(f"Agent next_move() returned out-of-bounds coordinates ({shot_r}, {shot_c}) in game {game_num}")
            
            # Apply move
            game.apply_move(action, shot_r, shot_c)
            moves += 1
        
        game_time = time.perf_counter() - game_start_time
        
        # Check if game completed successfully
        if game.is_over() and game.is_won():
            successful_games += 1
            move_counts.append(moves)
            game_times.append(game_time)
        elif moves >= max_moves:
            # Game didn't complete in reasonable time
            pass
        
        total_games += 1
    
    if total_games < NUM_GAMES:
        pytest.fail(f"Only {total_games} games were attempted out of {NUM_GAMES}")
    
    # Calculate statistics
    success_rate = successful_games / total_games if total_games > 0 else 0.0
    avg_game_time = sum(game_times) / len(game_times) if game_times else 0.0
    avg_target_latency_ms = sum(target_latencies) / len(target_latencies) if target_latencies else 0.0
    
    # Print statistics
    print("\nPerformance Statistics:")
    print(f"  Games completed: {successful_games} / {total_games}")
    print(f"  Success rate: {success_rate * 100:.2f}%")
    if move_counts:
        print(f"  Average moves per game: {sum(move_counts) / len(move_counts):.2f}")
        print(f"  Min moves: {min(move_counts)}")
        print(f"  Max moves: {max(move_counts)}")
    print(f"  Average game time: {avg_game_time:.3f} seconds")
    print(f"  Average next_move() latency: {avg_target_latency_ms:.3f} ms")
    
    # Verify success rate requirement
    if success_rate < MIN_SUCCESS_RATE:
        pytest.fail(
            f"Success rate {success_rate * 100:.2f}% is below minimum required {MIN_SUCCESS_RATE * 100:.0f}%"
        )
    
    # Verify target latency
    if avg_target_latency_ms > MAX_LATENCY_MS:
        pytest.fail(
            f"Average next_move() latency {avg_target_latency_ms:.3f} ms exceeds {MAX_LATENCY_MS} ms limit"
        )

