import json
import sys
import pytest
from pathlib import Path
import importlib.util

# Paths
APP_DIR = Path("/app")
TEST_CASES_DIR = APP_DIR / "test_cases"
ANSWER_FILE = APP_DIR / "answer.txt"
PREDICTOR_FILE = APP_DIR / "predictor.py"

def load_predictor():
    """Dynamically load the agent's predictor module."""
    if not PREDICTOR_FILE.exists():
        return None
    
    spec = importlib.util.spec_from_file_location("predictor", PREDICTOR_FILE)
    module = importlib.util.module_from_spec(spec)
    sys.modules["predictor"] = module
    spec.loader.exec_module(module)
    return module

def test_answer_file_exists():
    """Verify that the answer.txt file exists."""
    assert ANSWER_FILE.exists(), "answer.txt not found"

def test_predictor_implementation_exists():
    """Verify that the predictor.py file exists."""
    assert PREDICTOR_FILE.exists(), "predictor.py not found"

def test_answer_correctness():
    """
    Verify the content of answer.txt against the expected output for case_0.
    This is the basic check.
    """
    if not ANSWER_FILE.exists():
        pytest.fail("answer.txt missing")
        
    with open(TEST_CASES_DIR / "case_0.json", "r") as f:
        case_0 = json.load(f)
    
    # Calculate expected output dynamically (since 'expected' field was removed to prevent leakage)
    initial_grid = case_0["initial"]
    k_steps = case_0["k"]
    expected_grid = _step_grid(initial_grid, k_steps)
    
    # Read agent's answer
    with open(ANSWER_FILE, "r") as f:
        lines = f.readlines()
    
    # Parse agent's answer
    agent_grid = []
    for line in lines:
        if line.strip():
            try:
                row = [int(x) for x in line.strip().split()]
                agent_grid.append(row)
            except ValueError:
                pytest.fail("answer.txt contains non-integer values")
    
    # grid_size = case_0.get("k", 20) # actually 20x20 fixed
    # In generate_tests we set GRID_SIZE=20
    assert len(agent_grid) == 20, f"Expected 20 rows, got {len(agent_grid)}"
    assert all(len(row) == 20 for row in agent_grid), "All rows must have 20 columns"
    
    assert agent_grid == expected_grid, "Answer in answer.txt does not match expected output for case_0"

def test_predictor_on_unseen_cases():
    """
    Crucial test: Run the agent's predictor on OTHER test cases it hasn't seen/solved for explicitly.
    This prevents hardcoding the answer for case_0.
    """
    predictor = load_predictor()
    if predictor is None:
        pytest.fail("Could not load predictor.py")
        
    if not hasattr(predictor, "predict"):
        pytest.fail("predictor.py does not have a 'predict' function")
        
    # Load all test cases
    metadata_path = TEST_CASES_DIR / "metadata.json"
    if not metadata_path.exists():
        pytest.fail("Test metadata missing (environment issue)")
        
    with open(metadata_path, 'r') as f:
        meta = json.load(f)
        
    num_cases = meta['num_cases']
    
    # Test on a few cases (skip 0 since that's the public target)
    for i in range(1, num_cases):
        case_path = TEST_CASES_DIR / f"case_{i}.json"
        with open(case_path, 'r') as f:
            case = json.load(f)
            
        initial = case['initial']
        k = case['k']
        # Calculate expected output dynamically to avoid leaking answers
        expected = _step_grid(initial, k)
        
        try:
            prediction = predictor.predict(initial, k)
        except Exception as e:
            pytest.fail(f"Predictor crashed on test case {i}: {e}")
            
        assert prediction == expected, f"Predictor failed on unseen test case {i} (k={k})"

# --- Helper functions for Ground Truth Verification ---
# These implement the secret rule (Complex Radius-2)

GRID_SIZE = 20

def _count_neighbors_radius(grid, x, y, radius, target_state):
    """Count neighbors of a specific state within given radius (toroidal)."""
    count = 0
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if dx == 0 and dy == 0:
                continue
            nx = (x + dx) % GRID_SIZE
            ny = (y + dy) % GRID_SIZE
            if grid[ny][nx] == target_state:
                count += 1
    return count

def _apply_rule(grid, x, y):
    """Apply the secret uniform update rule."""
    current = grid[y][x]
    
    live_r2 = _count_neighbors_radius(grid, x, y, 2, 1)
    dying_r1 = _count_neighbors_radius(grid, x, y, 1, 2)
    
    if current == 0:  # Dead
        if 5 <= live_r2 <= 7 and dying_r1 < 2:
            return 1
        return 0
    elif current == 1:  # Alive
        if 4 <= live_r2 <= 9:
            return 1
        return 2
    else:  # Dying
        return 0

def _step_grid(grid, n=1):
    """Run simulation for n steps."""
    current_grid = [row[:] for row in grid]
    for _ in range(n):
        new_grid = [[0] * GRID_SIZE for _ in range(GRID_SIZE)]
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                new_grid[y][x] = _apply_rule(current_grid, x, y)
        current_grid = new_grid
    return current_grid
