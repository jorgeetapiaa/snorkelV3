# The Resonant Glass Matrix (Hyper-State Edition)
You are tasked with implementing a highly optimized simulation of a Resonant Crystalline Matrix for a massive number of steps K.

## The System State
1.  **Grid (G):** A list of N integers (0-255).
2.  **Resonance Energy (E):** An integer (0-255), initially 0.

## Operations
* **Mirror Index:** For any index i, the mirror index is M_i = N - 1 - i.
* **Rotations:**
    * `ROTR(x, n)`: Rotate Right.
    * `ROTL(x, n)`: Rotate Left.
    * Both are circular 8-bit shifts.

## Cycle Detection Protocol
Because K is very large (up to 10^18), you must implement cycle detection to skip redundant steps.
* **When to check:** At the very start of every step (before Phase 1).
* **State Key:** The cycle relies on the tuple `(Grid, Energy, t % 256)`.
* **Action:**
    1. Check if the current state key has been seen in a history dictionary.
    2. If seen, calculate the `period` and the remaining steps.
    3. Skip forward by adding `(remaining // period) * period` to `t`.
    4. **Crucial:** Clear the history dictionary after a jump to avoid invalid state lookups.

## Time Step Logic
For step `t` (1 to K):

### Phase 1: Energy Injection
Update Energy using the bitwise inverse of the Grid Sum.
`E = E XOR (~sum(G)) XOR (t MOD 256)`
*(Note: ~ is bitwise NOT. Compute sum, take NOT, ensure 8-bit result, then XOR. Result remains 8-bit).*

### Phase 2: Crystalline Reflection (Dynamic Direction)
Update every cell `G[i]` simultaneously based on the **Parity of E**.
* **Base Value:** `B = G[i] XOR G[M_i]`.
* **If E is Even:** `G_new[i] = ROTR(B, (E MOD 8)) + (t MOD 16)`
* **If E is Odd:** `G_new[i] = ROTL(B, (E MOD 8)) XOR (t MOD 16)`
*(All additions modulo 256. Use Grid state from start of step).*

### Phase 3: The Harmonic Skip Calculation
Determine if an additional time skip is required.
* **Condition:** If `E` is a **Perfect Square** in the range 0-255 AND `E > 16`.
* **Skip Amount:** If condition is met, `skip = E`. Otherwise, `skip = 0`.

### Time Update
Update the time step `t` using the skip calculated in Phase 3.
`t = t + 1 + skip`

### Phase 4: Resonance Dampening
Perform this check at the very end of the iteration, using the newly updated `t`.
* **Condition:** If `t` is a multiple of 256.
* **Action:** Invert the Energy: `E = (~E) MOD 256`.

## Input/Output
* Input: `n`, `k`, `initial_grid`.
* Output: Final `grid` list.

## Requirements
* **File:** `/app/matrix.py` -> `simulate(n, k, initial_grid)`.
* **Constraint:** K <= 10^18.