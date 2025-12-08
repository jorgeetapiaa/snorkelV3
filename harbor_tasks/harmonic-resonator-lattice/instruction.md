# The Harmonic Resonator Lattice

You are tasked with implementing a simulation of a coupled dual-layer lattice system for a massive duration K. The system represents a discrete acoustic field with interacting **Amplitudes** and **Phases**.

## The System State

1.  **Amplitude Array (A):** A list of N integers (0-255).
2.  **Phase Array (P):** A list of N integers (0-255).
3.  **Global Resonance (E):** An integer (0-255), initially 0.

## Operations

**Rotate Right (ROTR8):** A circular bitwise shift right of an 8-bit integer x by n positions.

`ROTR8(x, n) = ((x >> n) | (x << (8 - n))) & 255`

## Time Step Logic

For step t (1 to K):

### Phase 1: Global Resonance Injection
Update the global energy E based on the sum of current Amplitudes and the time step.

`E = (E ^ sum(A) ^ (t % 256)) % 256`

*(Note: ^ denotes bitwise XOR)*

### Phase 2: Amplitude Propagation
Update every `A[i]` simultaneously. The new amplitude depends on its left neighbor and its current phase.

`A_new[i] = ((A[i] + A[i-1]) % 256) ^ P[i]`

*Note:* `A[-1]` wraps to `A[N-1]`.

### Phase 3: Phase Drift
Update every `P[i]` simultaneously based on the **new** amplitude and global energy.

`P_new[i] = ROTR8( (P[i] + E) % 256, A_new[i] % 8 )`

### Phase 4: The Harmonic Skip (Cycle Trap)
Check if the Global Resonance E is a **Fibonacci Number** (considering only Fibonacci numbers <= 255: 0, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233).

* **Condition:** If E is in the Fibonacci set.
* **Action:** The system resonates harmonically. Skip time forward.
    * Increment t by E additional steps.
    * (Effective t = t + 1 + E).

## Input
* `n` (int): Lattice size (N <= 256).
* `k` (int): Total steps (1 <= K <= 10^18).
* `initial_amplitudes` (List[int]).
* `initial_phases` (List[int]).

## Requirements
* **File:** `/app/resonator.py`
* **Function:** `def simulate(n, k, init_amp, init_phase) -> (List[int], List[int])`
* **Output:** Returns a tuple `(Final_Amplitudes, Final_Phases)`.
* **Performance:** K is massive. You **must** implement cycle detection.
* **State Key:** To detect cycles, you must track Amplitudes, Phases, Global Energy, and `t % 256`.