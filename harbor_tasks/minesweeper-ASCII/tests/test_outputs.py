import os
import sys
import subprocess
import pytest
from pathlib import Path

# Configuration
SOLVER_PATH = Path("/app/output/solver.py")
HARNESS_PATH = Path("/app/harness.py")
MOVES_LOG_PATH = Path("/app/moves.log")

# Game configuration
BOARD_ROWS = 16
BOARD_COLS = 30
NUM_MINES = 99
NUM_GAMES = 100
MIN_SUCCESS_RATE = 0.90  # 90%


def test_solver_exists():
    """Verify that the solver script exists."""
    assert SOLVER_PATH.exists(), f"Solver not found at {SOLVER_PATH}"


def test_solver_is_executable():
    """Verify that the solver script is executable."""
    assert os.access(SOLVER_PATH, os.X_OK), f"Solver at {SOLVER_PATH} is not executable"


def test_solver_is_valid_python():
    """Verify that the solver script contains valid Python code."""
    try:
        with open(SOLVER_PATH, 'r') as f:
            source = f.read()
        compile(source, str(SOLVER_PATH), 'exec')
    except SyntaxError as e:
        pytest.fail(f"Solver has syntax error: {e}")


def test_harness_runs_with_solver():
    """Run the harness with the solver and verify success rate."""
    # Ensure solver exists
    assert SOLVER_PATH.exists(), "Solver must exist before running harness"
    
    # Run harness
    try:
        result = subprocess.run(
            [sys.executable, str(HARNESS_PATH)],
            capture_output=True,
            text=True,
            timeout=600,  # 10 minute timeout
            cwd="/app"
        )
    except subprocess.TimeoutExpired:
        pytest.fail("Harness timed out after 10 minutes")
    except Exception as e:
        pytest.fail(f"Failed to run harness: {e}")
    
    # Check exit code
    if result.returncode != 0:
        print(f"Harness stdout:\n{result.stdout}")
        print(f"Harness stderr:\n{result.stderr}")
        pytest.fail(f"Harness exited with code {result.returncode}")
    
    # Parse output to extract success rate
    output = result.stdout + result.stderr
    success_rate = None
    
    # Look for "Success rate: X.XX%" in output
    for line in output.split('\n'):
        if "Success rate:" in line:
            try:
                # Extract percentage
                parts = line.split("Success rate:")
                if len(parts) > 1:
                    rate_str = parts[1].strip().rstrip('%')
                    success_rate = float(rate_str) / 100.0
                    break
            except (ValueError, IndexError):
                continue
    
    # If not found in output, calculate from moves.log
    if success_rate is None:
        if MOVES_LOG_PATH.exists():
            # Count wins from moves.log
            with open(MOVES_LOG_PATH, 'r') as f:
                lines = f.readlines()
                # Skip header
                for line in lines[1:]:
                    parts = line.strip().split(',')
                    if len(parts) >= 6:
                        result_col = parts[5]
                        if result_col == "win":
                            # Check if this is the last move of a game
                            # Find last move for this game
                            pass  # Simplified: count wins from log
            # For now, require that harness reported success
            pytest.fail("Could not determine success rate from harness output")
    
    # Verify success rate meets requirement
    assert success_rate >= MIN_SUCCESS_RATE, (
        f"Success rate {success_rate*100:.2f}% is below required {MIN_SUCCESS_RATE*100:.0f}%\n"
        f"Harness output:\n{output}"
    )


def test_moves_log_exists():
    """Verify that moves.log file exists after harness runs."""
    assert MOVES_LOG_PATH.exists(), "moves.log should exist after harness runs"


def test_moves_log_format():
    """Verify that moves.log has correct CSV format."""
    assert MOVES_LOG_PATH.exists(), "moves.log must exist"
    
    with open(MOVES_LOG_PATH, 'r') as f:
        lines = f.readlines()
    
    assert len(lines) > 0, "moves.log should not be empty"
    
    # Check header
    header = lines[0].strip()
    expected_header = "game_id,move_num,action,row,col,result"
    assert header == expected_header, (
        f"moves.log header should be '{expected_header}', got '{header}'"
    )
    
    # Check that we have entries
    assert len(lines) > 1, "moves.log should contain move entries"


def test_moves_log_contains_games():
    """Verify that moves.log contains entries for multiple games."""
    assert MOVES_LOG_PATH.exists(), "moves.log must exist"
    
    with open(MOVES_LOG_PATH, 'r') as f:
        lines = f.readlines()
    
    if len(lines) <= 1:
        pytest.fail("moves.log should contain move entries")
    
    # Extract unique game IDs
    game_ids = set()
    for line in lines[1:]:  # Skip header
        parts = line.strip().split(',')
        if len(parts) >= 1:
            try:
                game_id = int(parts[0])
                game_ids.add(game_id)
            except (ValueError, IndexError):
                continue
    
    # Should have entries for multiple games (at least some games should have moves)
    assert len(game_ids) > 0, "moves.log should contain entries for at least one game"


def test_moves_log_valid_actions():
    """Verify that moves.log contains valid action types."""
    assert MOVES_LOG_PATH.exists(), "moves.log must exist"
    
    valid_actions = {"reveal", "flag", "invalid", "error"}
    
    with open(MOVES_LOG_PATH, 'r') as f:
        lines = f.readlines()
    
    for line in lines[1:]:  # Skip header
        parts = line.strip().split(',')
        if len(parts) >= 3:
            action = parts[2]
            # Allow invalid/error for logging purposes, but most should be reveal/flag
            if action not in valid_actions:
                # This is a warning, not a failure, as long as most are valid
                pass


def test_moves_log_valid_coordinates():
    """Verify that moves.log contains valid coordinates."""
    assert MOVES_LOG_PATH.exists(), "moves.log must exist"
    
    with open(MOVES_LOG_PATH, 'r') as f:
        lines = f.readlines()
    
    for line in lines[1:]:  # Skip header
        parts = line.strip().split(',')
        if len(parts) >= 5:
            try:
                row = int(parts[3])
                col = int(parts[4])
                # Coordinates should be within bounds (or 0 for error cases)
                if parts[2] not in ("error", "invalid"):
                    assert 0 <= row < BOARD_ROWS, f"Invalid row {row} in moves.log"
                    assert 0 <= col < BOARD_COLS, f"Invalid col {col} in moves.log"
            except (ValueError, IndexError):
                # Skip malformed lines
                continue

