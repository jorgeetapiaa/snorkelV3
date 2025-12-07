# The Hyper-Quantized Descent

You are tasked with implementing a "Hyper-Quantized" Neural Network optimizer simulation. The system uses integer-only arithmetic, specific prime-number modulo constraints, and a deterministic cycle.

## The System State
1.  **Weights ($W$):** List of $N$ integers (Signed 8-bit: -128 to 127).
2.  **Momentum ($M$):** List of $N$ integers (Unsigned 8-bit: 0-255).

## Data Generator
The input $X_t$ and Target $Y_t$ for step $t$ are deterministic and cyclic:
* $X_t = ((t \cdot 7) \oplus (t \gg 2)) \pmod{29}$
* $Y_t = (X_t \oplus 100) \pmod{29}$

*Note:* Data generation uses modulo **29** (a prime).

## The Epoch Logic
For epoch $t$ ($1$ to $K$):

### Phase 1: Forward Pass
1.  **Prediction ($P$):** $P = (\sum_{i=0}^{N-1} (W[i] \oplus X_t)) \pmod{256}$
2.  **Error ($E$):** $E = (P - Y_t) \pmod{256}$

### Phase 2: Update Dynamics
Update every weight $i$:
1.  **Noise Factor ($\eta$):** $\eta = (W[i] \oplus M[i] \oplus t) \pmod{16}$
2.  **Update Momentum:** $M_{new}[i] = (M[i] \cdot 2 + E + \eta) \pmod{256}$
3.  **Update Weight:** $W_{new}[i] = (W[i] - (M_{new}[i] \gg 1)) \pmod{256}$
    * *Constraint:* Convert $W_{new}[i]$ to signed 8-bit (-128 to 127) immediately.

### Phase 3: The Singularity Skip (Optimization Trap)
After the update, check the **Sum of Weights** ($S_W = \sum W_{new}$).
* **Condition:** If $S_W$ is a **Prime Number** (checking positive range 0-infinity).
* **Action:** The system stabilizes. Skip time.
    * Skip amount $\Delta = S_W$.
    * New $t = t + 1 + \Delta$.
    * *Note:* This skip does not alter $W$ or $M$, only the time $t$.

## Input
* `n` (int): Weights count ($N \le 128$).
* `k` (int): Total epochs ($1 \le K \le 10^{18}$).
* `initial_weights` (List[int]).

## Requirements
* **File:** `/app/optimizer.py`
* **Function:** `def train(n, k, initial_weights) -> List[int]`
* **Performance:** $K$ is massive. $O(K)$ solutions will timeout. You must implement Cycle Detection.