# The Cryptographic Automaton

You are tasked with implementing a highly optimized simulation of a 1D Cryptographic Cellular Automaton (CCA) for a massive number of steps $K$.

## The System State
1.  **Grid ($G$):** A list of $N$ 8-bit integers (0-255).
2.  **Chaos Register ($C$):** An 8-bit integer (0-255), initially $0$.

## Operations
**Rotate Left (ROTL8):** A circular bitwise shift left of an 8-bit integer $x$ by $n$ positions.
$$\text{ROTL8}(x, n) = ((x \ll n) \lor (x \gg (8 - n))) \ \& \ 255$$

## Time Step Logic
For step $t$ ($1$ to $K$):

### Phase 1: The Chaos Update
Update the Chaos Register based on the first and last element of the Grid and the current step $t$.
$$C = (C \oplus G[0] \oplus G[N-1] \oplus (t \pmod{256}))$$

### Phase 2: The Grid Mutation
Update every cell $G[i]$ simultaneously. The new value depends on the neighbors and the Chaos Register.
$$G_{new}[i] = \text{ROTL8}(G[i], (G[i-1] \pmod 8)) \oplus (G[i+1] + C)$$
*Note:* All additions are modulo 256. $G[-1]$ wraps to $G[N-1]$.

### Phase 3: The Entropy Skip (Cycle Acceleration)
After the grid update, check the **Population Count** (number of set bits) of the Chaos Register $C$.
* **Condition:** If `popcount(C)` is **Prime** (2, 3, 5, 7).
* **Action:** The system becomes unstable. Skip forward in time.
    * Increment $t$ by $C$ additional steps.
    * (The logic: $t = t + 1 + C$).

## Input
* `n` (int): Grid size ($N \le 256$).
* `k` (int): Total steps ($1 \le K \le 10^{18}$).
* `initial_grid` (List[int]).

## Requirements
* **File:** `/app/automaton.py`
* **Function:** `def simulate(n, k, initial_grid) -> List[int]`
* **Performance:** $K$ can be up to $10^{18}$. An $O(K)$ brute-force solution will fail. You **must** implement cycle detection.
* **State Key:** To detect cycles correctly, you must track the Grid, the Chaos Register, and the time step modulo 256 ($t \pmod{256}$).