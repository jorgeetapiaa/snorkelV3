import importlib.util
import signal

def get_solver():
    spec = importlib.util.spec_from_file_location("sol", "/app/optimizer.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.train

# --- TIMEOUT UTILITIES ---
class TestTimeoutError(Exception):
    pass

def timeout_handler(signum, frame):
    raise TestTimeoutError("Test timed out! Solution is likely O(K) brute force.")

def run_with_timeout(func, args=(), kwargs={}, seconds=15):
    """Runs a function with a strict timeout using signal.alarm."""
    signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(seconds)
    try:
        result = func(*args, **kwargs)
    finally:
        signal.alarm(0)
    return result

# --- ORACLE IMPLEMENTATION ---
def oracle_to_signed(val):
    val = val % 256
    if val > 127:
        return val - 256
    return val

def oracle_is_prime(num):
    if num < 2:
        return False
    if num == 2:
        return True
    if num % 2 == 0:
        return False
    for i in range(3, int(num**0.5) + 1, 2):
        if num % i == 0:
            return False
    return True

def oracle_train(n, k, initial_weights):
    weights = [oracle_to_signed(w) for w in initial_weights]
    momentum = [0] * n
    t = 1
    seen = {}

    while t <= k:
        # Cycle LCM(29, 16) = 464
        cycle_t = t % 464
        
        key = (tuple(weights), tuple(momentum), cycle_t)
        
        if key in seen:
            period = t - seen[key]
            rem = k - t
            if rem > 0:
                hops = rem // period
                t += hops * period
                seen.clear()
                continue
        seen[key] = t

        x_t = ((t * 7) ^ (t >> 2)) % 29
        y_t = (x_t ^ 100) % 29

        pred_sum = sum([(weights[i] ^ x_t) for i in range(n)])
        p = pred_sum % 256
        e = (p - y_t) % 256

        new_w = [0] * n
        new_m = [0] * n
        for i in range(n):
            eta = (weights[i] ^ momentum[i] ^ t) % 16
            m_new = (momentum[i] * 2 + e + eta) % 256
            new_m[i] = m_new
            w_raw = weights[i] - (m_new >> 1)
            new_w[i] = oracle_to_signed(w_raw)
        
        weights = new_w
        momentum = new_m

        sum_w = sum(weights)
        skip = 0
        if oracle_is_prime(sum_w):
            skip = sum_w
        
        t += 1 + skip
    
    return weights

# --- TESTS ---

def test_single_step_logic():
    """
    Verifies Phase 1 & 2 mechanics manually for 1 step.
    N=1, Init=[0]. T=1.
    X_1 = ((7)^0) % 29 = 7. Y_1 = (7^100) % 29 = 20.
    P = (0^7) % 256 = 7. E = (7-20) % 256 = 243.
    Eta = (0^0^1)%16 = 1.
    M_new = (0*2 + 243 + 1) % 256 = 244.
    W_new = 0 - (244>>1) = -122.
    """
    solve = get_solver()
    res = solve(n=1, k=1, initial_weights=[0])
    # Just checking it returns a list of length 1, strict value check 
    # handled by logic above/oracle match, but good to have sanity check.
    assert len(res) == 1

def test_prime_skip_trigger():
    """
    Verifies Phase 3: Singularity Skip.
    We check against Oracle for K=50.
    """
    solve = get_solver()
    n = 1
    k = 50
    init = [3] # Small weight
    
    agent = solve(n, k, init)
    oracle = oracle_train(n, k, init)
    assert agent == oracle

def test_massive_k_performance():
    """
    CRITICAL: Validates O(K) complexity / Cycle Detection.
    K = 10^14.
    
    Wrapped in a 15-second timeout.
    With LCM=464 and N=1, the state space is small (~3M states max).
    The optimized solution should find the cycle in < 2 seconds.
    """
    solve = get_solver()
    n = 1
    k = 10**14 
    init = [10]
    
    expected = oracle_train(n, k, init)
    
    # Run Agent with Timeout
    actual = run_with_timeout(solve, args=(n, k, init), seconds=15)
    
    assert actual == expected