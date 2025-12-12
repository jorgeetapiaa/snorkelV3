# Quantum Relay Signal Tracer — World Spec

This task describes a single sixteen-cycle signal transmission through a
quantum relay network. The transmission is fully described by three immutable
logs in `/app` and three observable artefacts that also live in `/app`.

## Network logs (read-only)

The world exposes three fixed transmission logs whose bytes never change:

- `/app/relay_transmission_log.txt` — main transmission log.
- `/app/quantum_coherence_log.txt` — coherence state log.
- `/app/entanglement_audit_log.txt` — entanglement verification log.

The exact contents of these files define all numeric constraints for this
transmission sequence.

### Network topology

The relay network consists of seven nodes labeled `ALPHA`, `BETA`, `GAMMA`,
`DELTA`, `EPSILON`, `ZETA`, and `OMEGA`. The signal originates at `ALPHA` and
must reach `OMEGA` over exactly sixteen cycles.

The network has directed edges with the following connections:

- `ALPHA` connects to: `BETA`, `GAMMA`
- `BETA` connects to: `GAMMA`, `DELTA`, `EPSILON`
- `GAMMA` connects to: `DELTA`, `ZETA`
- `DELTA` connects to: `EPSILON`, `ZETA`, `OMEGA`
- `EPSILON` connects to: `DELTA`, `ZETA`, `OMEGA`
- `ZETA` connects to: `EPSILON`, `OMEGA`
- `OMEGA` is the terminal node with no outgoing edges.

A signal at node `X` in cycle `N` may only move to a node `Y` where an edge
exists from `X` to `Y`, or it may remain at `X` (a `HOLD` operation) if
permitted by the relay state.

### Main transmission log

`relay_transmission_log.txt` contains exactly sixteen blocks of five lines:

1. `Cycle N` with `N` in `1..16`.
2. A pre-cycle status line in one of four forms:
   - `Status: Node=X, Charge=C, Coherence=H, Entanglement=E, Interference=I`
   - `Status: Node=X, Charge=C, [COHERENCE/ENTANGLEMENT DEGRADED]`
   - `Status: Node=X, [CHARGE FLUCTUATING], Interference=I`
   - `Status: [QUANTUM NOISE]`
   Whenever `X`, `C`, `H`, `E`, or `I` appear, they equal the actual Node,
   Charge, Coherence, Entanglement, or Interference at the start of that cycle.
   Corrupted fragments add no numeric information.
3. A relay action line that may name one of the operations `BOOST`, `TUNNEL`,
   `STABILIZE`, `HOLD`, or `COLLAPSE`, or may be corrupted. Whenever an
   operation name appears, it is the operation actually performed on that cycle.
4. A route decision line that may name a destination node, or may be corrupted.
   When a destination node appears, the signal moved to (or stayed at) that
   node on that cycle.
5. A post-cycle line in one of three forms:
   - `> Result: Node=X, Charge=C, Coherence=H, Entanglement=E, Interference=I.`
   - `> Result: Node=X, Charge=C, [METRICS UNSTABLE].`
   - `> Result: [DECOHERENCE EVENT]`
   Any values in a Result line equal the corresponding state at the end of
   that cycle. Corrupted fragments add no numeric information.

### Coherence log

`quantum_coherence_log.txt` contains one line for each cycle, in increasing
cycle order:

- Either `Cycle N: coherence=H, entanglement=E`, meaning that Coherence and
  Entanglement at the end of cycle `N` equal `H` and `E`.
- Or `Cycle N: [COHERENCE LOST]`, which adds no numeric information.

### Entanglement audit log

`entanglement_audit_log.txt` also contains one line per cycle:

- Either `Cycle N: audit pre_ent=P, post_ent=Q, charge_start=C1, charge_end=C2`
  which gives Entanglement and Charge at the start (`pre_ent`, `charge_start`)
  and end (`post_ent`, `charge_end`) of cycle `N`.
- Or `Cycle N: [NO AUDIT REQUIRED]`, which adds no additional numeric
  constraints.

Whenever numeric fields appear in this file, they exactly match the actual
transmission state.

## Transmission state and operations

The transmission revolves around five state variables:

- `Node` — current relay node, one of the seven node names.
- `Charge` — energy reserve, with `0 < Charge ≤ 100`.
- `Coherence` — quantum coherence level, with `0 ≤ Coherence ≤ 20`.
- `Entanglement` — entanglement strength, with `0 ≤ Entanglement ≤ 15`.
- `Interference` — noise accumulation, with `0 ≤ Interference ≤ 12`.

At the start of Cycle 1 the state is:

- `Node = ALPHA`
- `Charge = 80`
- `Coherence = 12`
- `Entanglement = 8`
- `Interference = 0`

Exactly one operation occurs on each cycle, chosen from the fixed set:

- `BOOST`
- `TUNNEL`
- `STABILIZE`
- `HOLD`
- `COLLAPSE`

The transmission lasts exactly sixteen cycles, so there are sixteen operations
in total.

## Operation laws

Let the state just before an operation be `(Node, Charge, Coherence,
Entanglement, Interference)`. Each operation has world laws that relate this
pre-state to an intermediate post-operation state on that cycle.

### BOOST

- Requires `Charge ≥ 15`.
- Charge decreases by 15.
- Coherence increases by 3 and is clamped to the range `0..20`.
- If `Interference ≥ 6` before the operation, Entanglement decreases by 2
  (but never below 0); otherwise Entanglement decreases by 1.
- Interference increases by 1.
- The signal may move to any adjacent node or remain at the current node.

### TUNNEL

- Requires `Charge ≥ 25` and `Entanglement ≥ 4`.
- Charge decreases by 25.
- Entanglement decreases by 4.
- Coherence decreases by 2 (but never below 0).
- If `Coherence ≥ 10` before the operation, Interference increases by 1;
  otherwise Interference increases by 3.
- The signal must move to an adjacent node (cannot remain).

### STABILIZE

- Requires `Charge ≥ 10`.
- Charge decreases by 10.
- Coherence increases by 2 and is clamped to the range `0..20`.
- Entanglement increases by 2 and is clamped to the range `0..15`.
- Interference decreases by 3 (but never below 0).
- The signal must remain at the current node.

### HOLD

- No charge requirement.
- Charge increases by 5 (clamped to maximum 100).
- Coherence decreases by 1 (but never below 0).
- If `Entanglement ≤ 3` before the operation, Interference increases by 2;
  otherwise Interference increases by 1.
- The signal must remain at the current node.

### COLLAPSE

- Requires `Entanglement ≥ 6` and `Coherence ≥ 5`.
- Entanglement decreases by 6.
- Coherence decreases by 5.
- Charge increases by 20 (clamped to maximum 100).
- Interference is set to 0.
- The signal may move to any adjacent node or remain at the current node.

## End-of-cycle laws and invariants

Each cycle also respects global effects that connect the post-operation state
to the end-of-cycle state:

1. Charge drift: If `Node` is `DELTA` or `EPSILON`, Charge decreases by 3
   (but never below 1).
2. Coherence decay: If `Interference ≥ 8`, Coherence decreases by 2
   (but never below 0).
3. Entanglement leak: If `Node` is `ZETA`, Entanglement decreases by 1
   (but never below 0).
4. Interference buildup: If the signal moved to a different node this cycle
   (not a `HOLD` or same-node decision), Interference increases by 1.
5. Proximity boost: If `Node` is `OMEGA` at this stage, Entanglement increases
   by 2 (clamped to maximum 15).

After these effects, the following always hold for every cycle described by
the logs:

- `Charge > 0` and `Charge ≤ 100`
- `Coherence ≥ 0` and `Coherence ≤ 20`
- `Entanglement ≥ 0` and `Entanglement ≤ 15`
- `Interference ≥ 0` and `Interference ≤ 12`

For each cycle, Charge changes that arise inside the operation laws count as
**operation charge cost** for that cycle. Charge changes that arise from
Charge drift in the global effects count as **drift charge loss** for that
cycle. The Charge increase from `HOLD` and `COLLAPSE` count as **charge
recovery** for that cycle. No other rule in this transmission changes Charge
except clamping.

## Path constraints

The signal must reach `OMEGA` by the end of Cycle 16. The signal cannot enter
`OMEGA` before Cycle 12 (any routing decision that would place the signal at
`OMEGA` before the end of Cycle 12 is invalid).

When the signal is at `OMEGA`, it must remain there for all subsequent cycles.
The only operations valid at `OMEGA` are `HOLD`, `STABILIZE`, and `COLLAPSE`.

## Global consistency and uniqueness

The three logs, the initial state, the operation laws, the end-of-cycle laws,
the path constraints, and the invariants jointly describe a single sixteen-
cycle transmission.

In this transmission:

- All numeric data in the three logs agree with one sequence of sixteen states,
  sixteen operations, and sixteen routing decisions that obey all laws above.
- Any other sixteen-cycle sequence would either disagree with at least one
  numeric snapshot in the logs or break a resource, path, or state constraint.

## Observable artefacts in a valid world

A valid world exposes three additional artefacts under `/app`, all encoded in
UTF-8 and consistent with the unique sixteen-cycle transmission.

### 1. `/app/reconstructed_sequence.txt` — operation and route choices

- The file contains exactly 16 non-empty lines and ends with a trailing newline.
- Each line has the form `Cycle N: OPERATION -> DESTINATION`.
- `N` ranges from 1 to 16, each cycle number appears exactly once, and there are
  no duplicates or gaps.
- `OPERATION` is one of `BOOST`, `TUNNEL`, `STABILIZE`, `HOLD`, `COLLAPSE`.
- `DESTINATION` is one of the seven node names.
- Spacing and capitalization match the example exactly.

### 2. `/app/transmission_timeline.json` — structured sixteen-cycle view

- The top-level JSON value is a list with exactly 16 elements.
- Each element is an object with exactly these keys:
  `cycle`, `operation`, `destination`,
  `node_start`, `node_end`,
  `charge_start`, `charge_end`,
  `coherence_start`, `coherence_end`,
  `entanglement_start`, `entanglement_end`,
  `interference_start`, `interference_end`.
- `cycle` is an integer in `1..16`.
- `operation` is one of the five operation names as an uppercase string.
- `destination` and `node_start`, `node_end` are node names as uppercase strings.
- All other fields are integers.
- Entries are ordered so that an entry with `cycle = N` appears before any entry
  with `cycle > N`.
- For each entry, `*_start` values describe the state at the start of that
  cycle, and `*_end` values describe the state after that cycle's operation and
  global effects.
- This timeline matches the transmission defined above and the sequence in
  `/app/reconstructed_sequence.txt` exactly.

### 3. `/app/transmission_summary.txt` — scalar metrics

- The file contains exactly eight non-empty lines, followed by a single trailing
  newline and no extra blank lines.
- The lines appear in this fixed order:
  1. `total_cycles: <integer>`
  2. `operation_counts: BOOST=<int>, TUNNEL=<int>, STABILIZE=<int>, HOLD=<int>, COLLAPSE=<int>`
  3. `total_operation_charge_cost: <integer>`
  4. `total_drift_charge_loss: <integer>`
  5. `total_charge_recovery: <integer>`
  6. `cycles_at_omega: <integer>`
  7. `max_interference: <integer>`
  8. `arrival_cycle: <integer>`
- `<integer>` denotes a plain decimal integer with no extra units.
- `total_cycles` is 16.
- `operation_counts` records how many times each operation appears in
  `/app/reconstructed_sequence.txt`, in the listed order.
- `total_operation_charge_cost` is the total Charge spent by operations across
  all sixteen cycles (sum of operation charge costs, not including drift).
- `total_drift_charge_loss` is the total Charge lost to drift at `DELTA` and
  `EPSILON` across all sixteen cycles.
- `total_charge_recovery` is the total Charge gained from `HOLD` and `COLLAPSE`
  operations across all sixteen cycles.
- `cycles_at_omega` is the number of cycles where the signal was at `OMEGA` at
  the end of the cycle.
- `max_interference` is the largest Interference value that appears at the start
  or end of any cycle in this transmission.
- `arrival_cycle` is the cycle number when the signal first arrived at `OMEGA`.

These three files do not change the transmission itself. They record facts
implied by the unique sixteen-cycle sequence that already satisfies the
transmission laws and all log constraints.
