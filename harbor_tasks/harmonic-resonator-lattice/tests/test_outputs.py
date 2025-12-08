import importlib.util

def get_solver():
    spec = importlib.util.spec_from_file_location("sol", "/app/resonator.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.simulate

def test_single_step_mechanics():
    """
    Validates Phase 1, 2, and 3 logic using manually calculated values.
    Input: N=2, A=[10, 20], P=[5, 5].
    Expected Output after 1 step: A=[27, 27], P=[132, 132].
    
    Calculation Reference:
    1. E = 0 ^ 30 ^ 1 = 31.
    2. A_new[0] = (10+20)^5 = 27. A_new[1] = (20+10)^5 = 27.
    3. P_new[0] = ROTR8((5+31)%256, 27%8=3) -> ROTR8(36, 3) = 132.
    """
    solve = get_solver()
    res_a, res_p = solve(n=2, k=1, init_amp=[10, 20], init_phase=[5, 5])
    
    assert res_a == [27, 27], f"Amplitude logic mismatch. Got {res_a}"
    assert res_p == [132, 132], f"Phase logic mismatch. Got {res_p}"

def test_fibonacci_skip_behavior():
    """
    Validates the 'Harmonic Skip' (Phase 4) by checking time dilation behavior.
    We verify the skip occurs by comparing K=1 vs K=4.
    
    Setup: N=2, A=[1, 1], P=[0, 0].
    Step 1 Calculation:
      - Sum(A)=2. E = 0^2^1 = 3.
      - 3 is a Fibonacci number.
      - Skip Action: t increments by (1 + E) = 4 steps.
      - Next t = 1 + 4 = 5.
    
    Verification:
      - If K=1, loop runs once.
      - If K=4, loop runs once (because next t=5 > K).
      - Therefore, result(K=1) MUST EQUAL result(K=4).
      - result(K=5) should differ (simulating a second step).
    """
    solve = get_solver()
    n = 2
    init_a = [1, 1]
    init_p = [0, 0]

    # Run for K=1
    res_k1 = solve(n, 1, init_a, init_p)
    
    # Run for K=4 (Should be identical if skip worked)
    res_k4 = solve(n, 4, init_a, init_p)

    # Run for K=5 (Should be different, proving loop continued)
    res_k5 = solve(n, 5, init_a, init_p)

    assert res_k1 == res_k4, "Fibonacci Skip failed: K=4 should have same result as K=1 due to time skip."
    assert res_k1 != res_k5, "Loop failed to continue: K=5 should have advanced state."

def test_output_constraints():
    """
    Validates the structure and bounds of the output for a large simulation.
    Ensures the agent handles N=256 and bounds correctly.
    """
    solve = get_solver()
    n = 256
    k = 100
    init_a = [1] * n
    init_p = [1] * n
    
    res_a, res_p = solve(n, k, init_a, init_p)
    
    # Check Types
    assert isinstance(res_a, list)
    assert isinstance(res_p, list)
    assert len(res_a) == n
    assert len(res_p) == n
    
    # Check Bounds (0-255)
    for val in res_a:
        assert 0 <= val <= 255, "Amplitude value out of 8-bit range"
    for val in res_p:
        assert 0 <= val <= 255, "Phase value out of 8-bit range"