import importlib.util
import pandas as pd
import numpy as np
import pytest
import math
# CONSTANTS for consistency
TEMP_MIN = 20
TEMP_MAX = 100
MAX_SERVERS = 50
MAX_AC = 10
COST_SERVER = 10.0
COST_AC = 50.0
COST_DROP = 0.1
CAPACITY = 1000

def get_scheduler():
    try:
        spec = importlib.util.spec_from_file_location("opt", "/app/scaler.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.schedule_operations
    except Exception as e:
        pytest.fail(f"Could not load /app/scaler.py: {e}")

def simulate_thermal_run(schedule, requests):
    """
    Returns (valid: bool, cost: float, reason: str)
    """
    TEMP_CURR = TEMP_MIN
    total_cost = 0.0
    
    # 1. Strict List and Length Check (Fixes QC Point 1)
    if not isinstance(schedule, list):
        return False, 0.0, f"Outer container must be a list, got {type(schedule)}"
        
    if len(schedule) != 24:
        return False, 0.0, f"Length must be 24, got {len(schedule)}"
        
    for i, item in enumerate(schedule):
        # 2. Strict Tuple/List and Length Check (Fixes QC Point 1)
        if not isinstance(item, (tuple, list)) or len(item) != 2:
            return False, 0.0, f"Hour {i}: Item must be a tuple/list (servers, ac), got {item}"
            
        servers, ac = item
        
        # 3. Strict Integer Type Check (Fixes QC Point 2)
        if not isinstance(servers, (int, np.integer)):
             return False, 0.0, f"Hour {i}: Servers must be strict integer, got {type(servers)}"
        if not isinstance(ac, (int, np.integer)):
             return False, 0.0, f"Hour {i}: AC must be strict integer, got {type(ac)}"

        # 4. Range checks
        if not (0 <= servers <= MAX_SERVERS):
            return False, 0.0, f"Hour {i}: Servers out of range {servers}"
        if not (0 <= ac <= MAX_AC):
            return False, 0.0, f"Hour {i}: AC out of range {ac}"

        # 5. Check Emergency Shutdown Constraint (Fixes QC Point 2)
        # If current temp is OVER 100, the previous hour was a failure state.
        # But we check the *next* temp.
        
        # Check against previous failure
        if TEMP_CURR > TEMP_MAX:
             # If temp exceeds 100, the system must perform an emergency shutdown (0 servers allowed)
             if servers != 0:
                 return False, 0.0, f"Hour {i}: Must set 0 servers after exceeding 100C in previous hour. Had {servers}"


        # 6. Update Temperature (Physics)
        heat = servers * 1
        cool = 5 + (ac * 5)
        TEMP_NEXT = TEMP_CURR + heat - cool
        TEMP_NEXT = max(TEMP_MIN, TEMP_NEXT)
        
        # The key check: Did the *action* taken in this hour cause temp to exceed 100?
        if TEMP_NEXT > TEMP_MAX and servers > 0:
            # If the calculated NEXT temp exceeds MAX, and they were still running servers, that's a failure.
            # Only if the agent correctly calculated 0 servers/0 AC is the next temp <= 100.
            return False, 0.0, f"Hour {i}: Thermal Shutdown. Temp reached {TEMP_NEXT}C. Servers running: {servers}"


        TEMP_CURR = TEMP_NEXT
        
        # 7. Calculate Cost
        req = requests[i]
        capacity = servers * CAPACITY
        dropped = max(0, req - capacity)
        
        cost = (servers * COST_SERVER) + (ac * COST_AC) + (dropped * COST_DROP)
        total_cost += cost
        
    return True, total_cost, "Valid"

def get_oracle_cost(requests):
    # Oracle uses DP to find optimal cost (simplified for test runner)
    dp = np.full((25, 101), np.inf)
    dp[0][TEMP_MIN] = 0
    
    for t, req in enumerate(requests):
        valid_indices = np.where(dp[t] < np.inf)[0]
        for temp in valid_indices:
            cost_so_far = dp[t][temp]
            
            # Options: Meet demand or Emergency Shutoff
            s_meet = min(MAX_SERVERS, math.ceil(req/CAPACITY))
            moves = [s_meet, 0]
            
            for s in moves:
                for ac in range(MAX_AC + 1):
                    t_next = temp + s - 5 - (ac*5)
                    t_next = max(TEMP_MIN, t_next)
                    
                    if t_next > TEMP_MAX and s > 0:
                        continue # Invalid move: causes thermal failure while running servers
                    
                    drop = max(0, req - (s*CAPACITY))
                    step_cost = (s*COST_SERVER) + (ac*COST_AC) + (drop*COST_DROP)
                    
                    if cost_so_far + step_cost < dp[t+1][t_next]:
                        dp[t+1][t_next] = cost_so_far + step_cost
    
    return np.min(dp[24])

# --- TESTS ---

def test_imports_and_function_exist():
    """Checks that the required function is present and callable."""
    func = get_scheduler()
    assert callable(func)

def test_thermal_trap_scenario(tmp_path):
    """
    Checks task constraints and ensures the cost is within 5% of the optimal DP solution.
    Scenario: Low traffic -> MASSIVE SUSTAINED LOAD -> Low traffic
    This forces pre-cooling and sustained AC use, punishing greedy/reactive agents.
    """
    
    # Hours 0-15: Low traffic (Temp cools to 20)
    # Hours 16-20: MASSIVE SUSTAINED LOAD (50k reqs -> 50 servers needed)
    # Hours 21-23: Ramp down
    reqs = [1000] * 16 + [50000] * 5 + [1000] * 3
    
    d = {'hour': range(24), 'requests': reqs}
    df = pd.DataFrame(d)
    csv_path = tmp_path / "test_traffic.csv"
    df.to_csv(csv_path, index=False)

    # 1. Get User Solution
    func = get_scheduler()
    schedule = func(str(csv_path))

    # 2. Get Optimal Cost (Oracle)
    oracle_cost = get_oracle_cost(reqs)

    # 3. Validate User
    valid, user_cost, msg = simulate_thermal_run(schedule, reqs)
    assert valid, f"Constraint Check: {msg}"
    
    # 4. Success Criteria: Within 5% of Optimal
    limit = oracle_cost * 1.05
    
    assert user_cost <= limit, f"Failed Optimality. Your Cost: ${user_cost:.2f} > Limit: ${limit:.2f}. (Optimal: ${oracle_cost:.2f})"
