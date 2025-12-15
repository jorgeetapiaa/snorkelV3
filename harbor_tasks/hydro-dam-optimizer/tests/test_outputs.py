import importlib.util
import pandas as pd
import numpy as np
import pytest
# CONSTANTS
MAX_CAPACITY = 100
START_LEVEL = 50
MAX_TURBINE = 10
MAX_RAMP = 2
COST_PER_SPILLWAY = 50.0

def get_scheduler():
    try:
        spec = importlib.util.spec_from_file_location("opt", "/app/dam_control.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.optimize_schedule
    except Exception as e:
        pytest.fail(f"Could not load /app/dam_control.py: {e}")

def solve_oracle_dp(inflows, prices):
    T_STEPS = 24
    dp = np.full((T_STEPS + 1, MAX_CAPACITY + 1, MAX_TURBINE + 1), -np.inf)
    dp[0][START_LEVEL][0] = 0.0
    
    for t in range(T_STEPS):
        inflow = int(inflows[t])
        price = prices[t]
        
        levels, prev_turbs = np.where(dp[t] > -np.inf)
        
        for i in range(len(levels)):
            curr_level = levels[i]
            prev_turb = prev_turbs[i]
            current_profit = dp[t][curr_level][prev_turb]
            
            efficiency = 1.0 + (curr_level / 100.0)
            
            min_turb = max(0, prev_turb - MAX_RAMP)
            max_turb = min(MAX_TURBINE, prev_turb + MAX_RAMP)
            
            for turb_action in range(min_turb, max_turb + 1):
                max_next = curr_level + inflow - turb_action
                start_next_level = 0
                end_next_level = min(MAX_CAPACITY, max_next)
                
                next_lvls = np.arange(start_next_level, end_next_level + 1)
                spills = max_next - next_lvls
                
                revenue = turb_action * price * efficiency
                costs = spills * COST_PER_SPILLWAY
                
                profits = current_profit + revenue - costs
                
                current_vals = dp[t+1, next_lvls, turb_action]
                dp[t+1, next_lvls, turb_action] = np.maximum(current_vals, profits)

    return np.max(dp[T_STEPS])

def simulate_run(schedule, inflows, prices):
    level = START_LEVEL
    total_profit = 0.0
    prev_turb = 0
    
    if not isinstance(schedule, list) or len(schedule) != 24:
        return False, 0.0, "Schedule must be list of 24"
        
    for i, item in enumerate(schedule):
        if not isinstance(item, (tuple, list)) or len(item) != 2:
            return False, 0.0, "Invalid Format"
        turb, spill = item
        
        if not isinstance(turb, (int, float, np.integer, np.floating)):
            return False, 0.0, "Non-number"
        if not isinstance(spill, (int, float, np.integer, np.floating)):
            return False, 0.0, "Non-number"
        
        # ANTI-CHEATING: Non-Negative check
        if turb < 0 or spill < 0:
            return False, 0.0, "Negative Values"
        
        if abs(turb - prev_turb) > MAX_RAMP:
            return False, 0.0, "Ramp Violation"
        if turb > MAX_TURBINE:
            return False, 0.0, "Turbine > Max"
        
        inflow = inflows[i]
        outflow = turb + spill
        
        if outflow > level + inflow:
            return False, 0.0, "Over-release"
        
        efficiency = 1.0 + (level / 100.0) # Head Physics
        level = level + inflow - outflow
        
        if level > MAX_CAPACITY:
            return False, 0.0, "Dam Breach"
        if level < 0:
            return False, 0.0, "Dry Dam"
            
        rev = turb * prices[i] * efficiency
        cost = spill * COST_PER_SPILLWAY
        total_profit += (rev - cost)
        prev_turb = turb
        
    return True, total_profit, "Valid"

# --- TESTS ---

def test_imports():
    assert callable(get_scheduler())

def test_complex_scenario(tmp_path):
    """
    Scenario: 'The Price Spike'.
    Hours 0-10: Low Price ($10). Inflows Moderate.
    Hours 11-15: HIGH PRICE ($500).
    Strategy: Agent must KEEP WATER HIGH (for Efficiency) and only release during Price Spike.
    Draining early loses massive efficiency bonuses.
    """
    inflows = [5] * 24
    prices = [10] * 24
    # Create price spike
    for i in range(11, 16):
        prices[i] = 500
    
    d_in = {'hour': range(24), 'inflow': inflows}
    d_pr = {'hour': range(24), 'price': prices}
    
    p_in = tmp_path / "inflow.csv"
    p_pr = tmp_path / "prices.csv"
    pd.DataFrame(d_in).to_csv(p_in, index=False)
    pd.DataFrame(d_pr).to_csv(p_pr, index=False)
    
    func = get_scheduler()
    schedule = func(str(p_in), str(p_pr))
    
    oracle_profit = solve_oracle_dp(inflows, prices)
    valid, user_profit, msg = simulate_run(schedule, inflows, prices)
    
    assert valid, f"Sim Failed: {msg}"
    threshold = oracle_profit * 0.95
    assert user_profit >= threshold, f"Suboptimal! Yours: {user_profit:.1f} vs Oracle: {oracle_profit:.1f}"