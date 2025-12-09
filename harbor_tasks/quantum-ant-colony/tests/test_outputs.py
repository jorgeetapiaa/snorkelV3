import importlib.util
def get_solver():
    spec = importlib.util.spec_from_file_location("sol", "/app/solver.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.solve

class TrueOracle:
    def run(self, n, k, initial_grid):
        grid = list(initial_grid)
        phase = 0
        t = 0
        seen_states = {}
        
        while t < k:
            state_key = (tuple(grid), phase)
            
            if state_key in seen_states:
                prev_t = seen_states[state_key]
                cycle_time = t - prev_t
                rem = k - t
                if cycle_time > 0:
                    hops = rem // cycle_time
                    t += hops * cycle_time
                    seen_states.clear()
                    if t >= k:
                        break
                    continue
            
            seen_states[state_key] = t
            
            # Phase 1
            phase = (phase + 1) % 8
            
            # Phase 2
            new_grid = list(grid)
            for j in range(n // 2):
                val_l = grid[2*j]
                val_r = grid[2*j+1]
                new_grid[2*j] = (val_l + val_r + phase) % 256
                new_grid[2*j+1] = (val_l ^ val_r) % 256
            grid = new_grid
            
            # Phase 3
            # Unconditional rotation
            shift = phase % n
            grid = grid[shift:] + grid[:shift]
                
            # Phase 4
            cost = 1 + (grid[0] % (phase + 1))
            t += cost
            
        return grid

def test_even_n_pairing_logic():
    """
    Verifies Phase 1 Pairwise Entanglement with Phase interaction.
    Input: N=2, G=[10, 20]. T=0, P=0.
    Step 1:
      P becomes 1.
      L=10, R=20.
      NewL = (10+20+1)%256 = 31.
      NewR = (10^20)%256 = 30.
      Grid before rotate: [31, 30].
      Rotate Left by P=1: [30, 31].
      Cost = 1 + (30 % (1+1)) = 1 + (30%2) = 1.
      T becomes 1.
    """
    solve = get_solver()
    # K=1 ensures we run exactly one loop iteration
    res = solve(n=2, k=1, initial_grid=[10, 20])
    assert res == [30, 31]

def test_massive_k_variable_cycle():
    """
    Verifies Cycle Detection with Variable Time.
    K = 10^18.
    We use [10, 20] to ensure the Grid and Phase change dynamically,
    causing the Time Cost to fluctuate (1, 2, etc).
    If the agent assumes constant cost (Cost=1), they will miscalculate the jump.
    """
    solve = get_solver()
    oracle = TrueOracle()
    
    n = 2
    # Non-zero init forces variable costs via (G[0] % (P+1))
    init = [10, 20]
    k_massive = 10**18
    
    agent_res = solve(n, k_massive, init)
    oracle_res = oracle.run(n, k_massive, init)
    
    assert agent_res == oracle_res