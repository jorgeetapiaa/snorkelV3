import importlib.util
import time

def get_solver():
    spec = importlib.util.spec_from_file_location("sol", "/app/automaton.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.simulate

# --- NAIVE ORACLE (Independent Verification) ---
# This uses simple, un-optimized logic. It is our "Ground Truth".
def naive_rotl8(x, n):
    n = n % 8
    return ((x << n) | (x >> (8 - n))) & 255

def naive_simulate(n, k, initial_grid):
    PRIMES = {2, 3, 5, 7}
    grid = list(initial_grid)
    chaos = 0
    t = 1
    
    # BRUTE FORCE loop. No cycle detection. 
    # If the agent matches this, the agent is correct.
    while t <= k:
        # Phase 1: Chaos
        chaos = chaos ^ grid[0] ^ grid[n-1] ^ (t % 256)
        
        # Phase 2: Grid
        new_grid = [0] * n
        for i in range(n):
            left = grid[(i-1)%n]
            right = grid[(i+1)%n]
            t1 = naive_rotl8(grid[i], left)
            t2 = (right + chaos) % 256
            new_grid[i] = t1 ^ t2
        grid = new_grid
        
        # Phase 3: Skip Logic
        # (We implement the rule simply here to verify the agent's complex implementation)
        if bin(chaos).count('1') in PRIMES:
            t += chaos
        t += 1
        
    return grid

# --- TESTS ---

def test_single_step_logic():
    """
    Verifies the basic math mechanics for a single step.
    """
    solve = get_solver()
    # K=1 is easy to verify mentally or via naive oracle
    # N=2, Grid=[1, 2]
    res = solve(n=2, k=1, initial_grid=[1, 2])
    expected = naive_simulate(n=2, k=1, initial_grid=[1, 2])
    assert res == expected

def test_cycle_logic_correctness():
    """
    Verifies that the Agent's cycle detection logic produces the CORRECT result.
    We use K=5000. 
    - This is large enough that the 'skip' logic MUST trigger many times.
    - It is small enough that our Naive Simulator can compute the truth in <0.1s.
    If the Agent matches the Naive Simulator here, their cycle/skip math is correct.
    """
    solve = get_solver()
    n = 3
    k = 5000
    init = [10, 20, 30]
    
    # Run Ground Truth (Brute Force)
    expected = naive_simulate(n, k, init)
    
    # Run Agent (Optimized)
    actual = solve(n, k, init)
    
    assert actual == expected

def test_massive_k_speed():
    """
    Verifies PERFORMANCE.
    We pass K = 10^18.
    We do NOT check the output value (impossible to know without re-implementing solution).
    Instead, we check that it runs FAST. 
    If the agent brute forces, this will hang and the test will fail (timeout).
    """
    solve = get_solver()
    n = 3
    k = 10**18
    init = [100, 200, 50]
    
    start_time = time.time()
    # Just running this proves they aren't doing a loop of 10^18
    solve(n, k, init)
    end_time = time.time()
    
    # Should be effectively instant (< 1 second)
    assert (end_time - start_time) < 2.0