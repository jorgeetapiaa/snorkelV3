# The Entangled Spin Chain (Phase Shift Edition)

You must simulate a quantum spin chain of `N` particles until the internal system time `T` reaches or exceeds `K`.

## The State Variables
1.  **Grid (G):** A list of `N` integers (0-255).
2.  **Phase Shift (P):** Integer (0-7). Initially 0.
3.  **System Time (T):** Integer. Initially 0.

**Constraint:** `N` must be an **Even** number.

## The Simulation Step Logic
While `T < K`, execute the following phases:

### Phase 1: The Phase Shift
Update `P`:
* `P = (P + 1) % 8`.

### Phase 2: Pairwise Entanglement
Iterate through the grid in pairs `(2*j, 2*j + 1)`.
For each pair index `j` from 0 to `N/2 - 1`:
* Let `Left = G[2*j]` and `Right = G[2*j + 1]`.
* **Transform:**
    * `NewL = (Left + Right + P) % 256`.
    * `NewR = (Left ^ Right) % 256`.
* Update `G` synchronously (use old values for calculation).

### Phase 3: Global Spin
Rotate the entire Grid `G` to the **Left** by `P` positions.
* *Definition:* Index `i` moves to `i - P`. Wrap around.

### Phase 4: Variable Time Dilation
Increment the System Time `T`.
* The time cost is variable and depends on the Phase Shift.
* `Cost = 1 + (G[0] % (P + 1))`.
* `T = T + Cost`.

## Input
* `n` (int): Number of particles (Even, `N <= 256`).
* `k` (int): Target System Time (`1 <= K <= 10^18`).
* `initial_grid` (List[int]).

## Output
* List of `N` integers (The final state of Grid `G`).

## Requirements
* **File:** `/app/solver.py` -> `def solve(n, k, initial_grid)`.
* **Cycle Detection:** Mandatory.
    * **Critical Warning:** `K` is a **System Time** threshold, not a loop iteration count.
    * Since `Cost` varies per step, the "Time Duration" of a cycle is the sum of costs in that cycle, not the number of steps.
    * **Protocol:**
        1. Track state `(Grid, P)` mapped to the current `System Time (T)`.
        2. If state repeats, calculate `Cycle_Time_Delta = T_current - T_prev`.
           * *Clarification:* `T_current` and `T_prev` are the accumulated System Time values. `Cycle_Time_Delta` is the total time cost of one loop.
        3. Calculate remaining time: `Rem_Time = K - T_current`.
        4. Jump: `T_current += Cycle_Time_Delta * (Rem_Time // Cycle_Time_Delta)`.
        5. Clear history and resume the simulation loop normally until `T >= K`.