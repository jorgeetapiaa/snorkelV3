import importlib.util

def get_solver():
    spec = importlib.util.spec_from_file_location("sol", "/app/matrix.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.simulate

# --- ORACLE ---
def oracle_rotr(x, n):
    n = n % 8
    return ((x >> n) | (x << (8 - n))) & 255

def oracle_rotl(x, n):
    n = n % 8
    return ((x << n) | (x >> (8 - n))) & 255

def oracle_simulate(n, k, initial_grid):
    # Squares > 16
    SQUARES = {25, 36, 49, 64, 81, 100, 121, 144, 169, 196, 225}
    grid = list(initial_grid)
    energy = 0
    t = 1
    seen = {}

    while t <= k:
        key = (tuple(grid), energy, t % 256)
        if key in seen:
            period = t - seen[key]
            rem = k - t
            if rem > 0:
                t += (rem // period) * period
                seen.clear()
                continue
        seen[key] = t

        # Phase 1
        g_sum = sum(grid)
        inv_sum = (~g_sum) & 255
        energy = (energy ^ inv_sum ^ (t % 256))

        # Phase 2
        new_grid = [0] * n
        rot = energy % 8
        tm = t % 16
        for i in range(n):
            base = grid[i] ^ grid[n - 1 - i]
            if energy % 2 == 0:
                val = oracle_rotr(base, rot)
                new_grid[i] = (val + tm) % 256
            else:
                val = oracle_rotl(base, rot)
                new_grid[i] = (val ^ tm)
        grid = new_grid

        # Phase 3
        if energy in SQUARES:
            t += energy
        
        t += 1 # Normal increment

        # Phase 4
        if t % 256 == 0:
            energy = (~energy) & 255

    return grid

# --- TESTS ---
def test_complex_phases():
    """
    Verifies the Even/Odd logic switch and Bitwise NOT injection.
    k=1 is enough to test Phase 1 & 2.
    """
    solve = get_solver()
    # N=2, G=[0,0]. T=1.
    # Sum=0. ~Sum = 255.
    # E = 0 ^ 255 ^ 1 = 254 (Even).
    # Phase 2 (Even): ROTR(0^0, 254%8) + 1%16 = 0 + 1 = 1.
    # Result: [1, 1]
    res = solve(n=2, k=1, initial_grid=[0, 0])
    assert res == [1, 1]

def test_long_run_dampening():
    """
    Runs K=300 to ensure Phase 4 (Dampening at t%256==0) triggers
    and matches Oracle.
    """
    solve = get_solver()
    n = 3
    k = 300
    init = [10, 20, 30]
    assert solve(n, k, init) == oracle_simulate(n, k, init)

def test_massive_k_hard_mode():
    """
    Cycle detection with complex state logic.
    """
    solve = get_solver()
    n = 2
    k = 10**12
    init = [50, 100]
    expected = oracle_simulate(n, k, init)
    actual = solve(n, k, init)
    assert actual == expected