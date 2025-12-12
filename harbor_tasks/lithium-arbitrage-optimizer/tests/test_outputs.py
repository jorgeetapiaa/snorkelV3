import importlib.util
import pandas as pd


def get_optimizer():
    try:
        spec = importlib.util.spec_from_file_location("opt", "/app/optimizer.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.optimize_schedule
    except Exception as e:
        assert False, f"Could not load /app/optimizer.py: {e}"

def simulate_battery(schedule):
    """
    Returns (valid: bool, final_charge: float, reason: str)
    """
    MAX_CAPACITY = 10.0
    MAX_POWER = 2.0
    RAMP_LIMIT = 1.0 
    EFFICIENCY = 0.9
    
    current_charge = 0.0
    prev_action = 0.0 
    
    if len(schedule) != 24:
        return False, 0.0, f"Length {len(schedule)} != 24"
        
    for i, action in enumerate(schedule):
        # 1. Check Power
        if abs(action) > MAX_POWER + 1e-5:
            return False, 0.0, f"Hour {i}: Power {action} > {MAX_POWER}"
            
        # 2. Check Ramp
        diff = abs(action - prev_action)
        if diff > RAMP_LIMIT + 1e-5:
            return False, 0.0, f"Hour {i}: Ramp violation. Prev {prev_action}, Curr {action}, Diff {diff} > {RAMP_LIMIT}"
            
        # 3. Check Capacity
        if action < 0:
            energy_in = abs(action)
            if current_charge + energy_in > MAX_CAPACITY + 1e-5:
                return False, 0.0, f"Hour {i}: Overcharge"
            current_charge += energy_in
        elif action > 0:
            drain = action / EFFICIENCY
            if current_charge - drain < -1e-5:
                 return False, 0.0, f"Hour {i}: Overdischarge"
            current_charge -= drain
            
        prev_action = action
        
    return True, current_charge, "Valid"

# --- TESTS ---

def test_imports_and_function_exist():
    func = get_optimizer()
    assert callable(func)

def test_hard_constraints_on_synthetic_data(tmp_path):
    prices = [10.0, 100.0] * 12
    d = {'hour': range(24), 'price_per_mwh': prices}
    df = pd.DataFrame(d)
    csv_path = tmp_path / "test_prices.csv"
    df.to_csv(csv_path, index=False)
    
    func = get_optimizer()
    schedule = func(str(csv_path))
    
    valid, final_charge, msg = simulate_battery(schedule)
    assert valid, f"Physics Violation: {msg}"
    
    # Calculate Profit
    revenue = sum([a * p for a, p in zip(schedule, prices)])
    cost = sum([abs(a) * 10.0 for a in schedule]) 
    profit = revenue - cost
    
    assert profit > 50.0, f"Profit {profit} too low. Must be > 50."
    assert final_charge < 1e-4, f"Battery must be empty at end. Left: {final_charge}"