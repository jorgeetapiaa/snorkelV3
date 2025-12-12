# Coherence Buffer Packet Tracker

You are given three immutable transmission logs that describe a 16-cycle quantum relay event. Some log fragments are corrupted, but together they provide enough numeric constraints to uniquely determine the operation performed in each cycle and the full per-cycle state evolution.

Your task is to reconstruct the complete transmission and write the following three output artefacts under `/app`:

1. `/app/reconstructed_operations.txt`

   - One line per cycle in the exact format `Cycle N: OPERATION_NAME` (16 lines total).

2. `/app/transmission_timeline.json`

   - A 16-entry JSON list where each entry records the start and end state for that cycle and the chosen operation.

3. `/app/transmission_summary.txt`
   - An 8-line summary containing the required scalar metrics derived from the reconstructed timeline.

Your submission is evaluated by checking that these files exist, match the required schemas and exact line formats, and are consistent with the unique transmission implied by the logs and the state-machine rules below.

## Network logs (read-only)

The world exposes three fixed transmission logs whose bytes never change:

- `/app/relay_transmission_log.txt` — main relay log.
- `/app/entanglement_state_log.txt` — quantum entanglement state log.
- `/app/interference_trace_log.txt` — interference pattern log.

The exact contents of these files define all numeric constraints for this
transmission sequence.

### Main transmission log

`relay_transmission_log.txt` contains exactly sixteen blocks of four lines:

1. `Cycle N` with `N` in `1..16`.

2. A start-of-cycle status line in one of three forms:

   - `Status: Qubits Q/64, Buffer B, Coherence C, Noise N`
   - `Status: Qubits Q/64, Buffer B, [COHERENCE/NOISE CORRUPTED]`
   - `Status: [CORRUPTED]`

   Whenever `Q`, `B`, `C`, or `N` appear, they equal the actual Qubits, Buffer,
   Coherence, or Noise at the start of that cycle. Corrupted fragments add no
   numeric information.

3. A narrative line that may name one of the operations `AMPLIFY`, `COMPRESS`,
   `ENTANGLE`, `PURIFY`, or `BURST_TRANSMIT`, or may be corrupted. Whenever an
   operation name appears, it is the operation actually performed on that cycle.

4. A Metrics line in one of three forms:

   - `> Metrics: Qubits now Q, Buffer now B, Coherence now C, Noise now N.`
   - `> Metrics: Qubits now Q, buffer fluctuating, other readings unstable.`
   - `> Metrics: [READINGS CORRUPTED]`

   Any numbers in a Metrics line equal the Qubits, Buffer, Coherence, or Noise
   at the end of that cycle. Corrupted fragments add no numeric information.

### Entanglement log

`entanglement_state_log.txt` contains one line for each cycle, in increasing
cycle order:

- Either `Cycle N: coherence=C, noise=N`, meaning that Coherence and Noise at
  the end of cycle `N` equal `C` and `N`.
- Or `Cycle N: [ENTANGLEMENT DATA LOST]`, which adds no numeric information.

### Interference log

`interference_trace_log.txt` also contains one line per cycle:

- Either
  `Cycle N: interference_trace pre_coh=P, post_coh=Q, qubits_start=S, qubits_end=E`
  which gives Coherence and Qubits at the start (`pre_coh`, `qubits_start`) and
  end (`post_coh`, `qubits_end`) of cycle `N`.
- Or `Cycle N: [NO INTERFERENCE DETECTED]`, which adds no additional numeric
  constraints.

Whenever numeric fields appear in this file, they exactly match the actual
transmission.

## Network state and operations

The transmission revolves around four integer-valued state variables:

- `Qubits` — quantum data units remaining, with `0 < Qubits ≤ 64`.
- `Buffer` — temporary storage capacity, with `Buffer ≥ 0`.
- `Coherence` — quantum coherence level, with `0 ≤ Coherence ≤ 5`.
- `Noise` — environmental interference level, with `0 ≤ Noise ≤ 12`.

At the start of Cycle 1 the state is:

- `Qubits = 64`
- `Buffer = 8`
- `Coherence = 3`
- `Noise = 0`

Exactly one operation occurs on each cycle, chosen from the fixed set:

- `AMPLIFY`
- `COMPRESS`
- `ENTANGLE`
- `PURIFY`
- `BURST_TRANSMIT`

The transmission lasts exactly sixteen cycles, so there are sixteen operations
in total.

## Operation laws

Let the state just before an operation be `(Qubits, Buffer, Coherence, Noise)`.
Each operation has world laws that relate this pre-state to an intermediate
post-operation state on that cycle.

### AMPLIFY

- Requires `Buffer ≥ 3`.
- Buffer decreases by 3.
- Qubits increase by 5.
- If `Coherence ≥ 3` before the operation, Qubits increase by an additional 2
  and Noise increases by 1.
- If `Coherence < 3` before the operation, Noise increases by 2.
- Qubits are clamped to the range `1..64`.

### COMPRESS

- Requires `Qubits ≥ 6`.
- Qubits decrease by 6.
- Buffer increases by 4.
- Coherence decreases by 1 but never below 0.
- If `Noise ≥ 6` before the operation, Coherence decreases by an additional 1
  (still clamped at 0).

### ENTANGLE

- Requires `Buffer ≥ 2` and `Coherence < 5`.
- Buffer decreases by 2.
- Coherence increases by 2, clamped to 5.
- If `Noise > 0` before the operation, Noise decreases by 1.
- If `Noise = 0` before the operation, Qubits increase by 1 (clamped to 64).

### PURIFY

- Requires `Coherence ≥ 1`.
- Coherence decreases by 1.
- Noise decreases by 3, clamped at 0.
- Buffer increases by 1.
- If `Noise ≥ 8` before the operation, Qubits decrease by 2.

### BURST_TRANSMIT

- Requires `Qubits ≥ 10` and `Buffer ≥ 4`.
- Qubits decrease by 10.
- Buffer decreases by 4.
- Base Noise gain equals 4.
- If `Coherence ≥ 4` before the operation, Noise gain is reduced by 2.
- If `Coherence ≤ 1` before the operation, Noise gain increases by 2 and Qubits
  decrease by an additional 3.
- Noise increases by the final Noise gain.

## End-of-cycle laws and invariants

Each cycle also respects global effects that connect the post-operation state to
the end-of-cycle state:

1. Buffer regeneration: Buffer increases by 2.

2. Noise accumulation: Noise increases by 1.

3. Coherence decay: whenever `Noise ≥ 8` at this stage, Coherence decreases by 1
   (clamped at 0).

4. Quantum loss: whenever `Noise ≥ 10` at this stage, Qubits decrease by 1.

After these effects, the following always hold for every cycle described by the
logs:

- `Qubits > 0`
- `Buffer ≥ 0`
- `0 ≤ Coherence ≤ 5`
- `0 ≤ Noise ≤ 12`

For each cycle, Qubit changes that arise from `Noise ≥ 10` in the global effects
count as **quantum decay** loss for that cycle. All other Qubit decreases count
as **operation** Qubit loss for that cycle.

## Global consistency and uniqueness

The three logs, the initial state, the operation laws, the end-of-cycle laws,
and the invariants jointly describe a single sixteen-cycle transmission.

In this transmission:

- All numeric data in the three logs agree with one sequence of sixteen states
  and sixteen operations that obey all laws above.
- Any other sixteen-cycle operation sequence would either disagree with at least
  one numeric snapshot in the logs or break a resource or state constraint.

## Observable artefacts in a valid world

A valid world exposes three additional artefacts under `/app`, all encoded in
UTF-8 and consistent with the unique sixteen-cycle transmission.

### 1. `/app/reconstructed_operations.txt` — operation choices

- The file contains exactly 16 non-empty lines and ends with a trailing newline.
- Each line has the form `Cycle N: OPERATION_NAME`.
- `N` ranges from 1 to 16, each cycle number appears exactly once, and there are
  no duplicates or gaps.
- `OPERATION_NAME` is one of `AMPLIFY`, `COMPRESS`, `ENTANGLE`, `PURIFY`,
  `BURST_TRANSMIT`.
- Spacing and capitalization match the example exactly.

### 2. `/app/transmission_timeline.json` — structured sixteen-cycle view

- The top-level JSON value is a list with exactly 16 elements.
- Each element is an object with exactly these keys:
  `cycle`, `operation`,
  `qubits_start`, `qubits_end`,
  `buffer_start`, `buffer_end`,
  `coherence_start`, `coherence_end`,
  `noise_start`, `noise_end`.
- `cycle` is an integer in `1..16`.
- `operation` is one of the five operation names as an uppercase string.
- All other fields are integers.
- Entries are ordered so that an entry with `cycle = N` appears before any entry
  with `cycle > N`.
- For each entry, `*_start` values describe the state at the start of that
  cycle, and `*_end` values describe the state after that cycle's operation and
  global effects.
- This timeline matches the transmission defined above and the operation
  sequence in `/app/reconstructed_operations.txt` exactly.

### 3. `/app/transmission_summary.txt` — scalar metrics

- The file contains exactly eight non-empty lines, followed by a single trailing
  newline and no extra blank lines.
- The lines appear in this fixed order:
  1. `total_cycles: <integer>`
  2. `operation_counts: AMPLIFY=<int>, COMPRESS=<int>, ENTANGLE=<int>, PURIFY=<int>, BURST_TRANSMIT=<int>`
  3. `qubits_lost_from_operations: <integer>`
  4. `qubits_lost_from_decay: <integer>`
  5. `buffer_gained_total: <integer>`
  6. `cycles_with_high_coherence: <integer>`
  7. `max_noise_reached: <integer>`
  8. `final_qubits: <integer>`
- `<integer>` denotes a plain decimal integer with no extra units.
- `total_cycles` is 16.
- `operation_counts` records how many times each operation appears in
  `/app/reconstructed_operations.txt`, in the listed order.
- `qubits_lost_from_operations` is the total Qubit decrease from operations
  (COMPRESS, BURST_TRANSMIT reductions, PURIFY high-noise penalty) across all
  sixteen cycles.
- `qubits_lost_from_decay` is the total Qubit decrease from quantum decay
  (Noise ≥ 10 end-of-cycle effect) across all sixteen cycles.
- `buffer_gained_total` is the sum of all Buffer increases from operations
  (COMPRESS +4, PURIFY +1) plus regeneration (+2 per cycle), minus Buffer
  consumed by operations, giving net Buffer change from start to end.
- `cycles_with_high_coherence` is the number of cycles whose Coherence value at
  the start of the cycle is 4 or 5; this quantity matches the count of entries
  in `/app/transmission_timeline.json` whose `coherence_start` is at least 4.
- `max_noise_reached` is the largest Noise value that appears at the start or
  end of any cycle in this transmission; equivalently, it is the maximum of all
  `noise_start` and `noise_end` values across the 16 entries in
  `/app/transmission_timeline.json`.
- `final_qubits` is the `qubits_end` value of the Cycle 16 entry in
  `/app/transmission_timeline.json`.

These three files do not change the transmission itself. They record facts
implied by the unique sixteen-cycle sequence that already satisfies the network
laws and all log constraints.
