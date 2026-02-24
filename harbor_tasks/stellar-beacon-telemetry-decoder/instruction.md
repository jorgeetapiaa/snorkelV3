# Stellar Beacon Telemetry Decoder — World Spec

This task describes a single transmission window of 16 telemetry frames from the
deep-space probe Beacon-7. The transmission is fully described by three immutable
log files in `/app` and three observable artefacts that also live in `/app`.

## Transmission logs (read-only)

The world exposes three fixed telemetry logs whose bytes never change:

- `/app/beacon_primary.log` — primary telemetry stream.
- `/app/beacon_parity.log` — parity and checksum fragments.
- `/app/beacon_thermal.log` — thermal subsystem correlation data.

The exact contents of these files define all numeric constraints for this transmission.

### Primary telemetry log

`beacon_primary.log` contains exactly sixteen blocks of five lines:

1. `Frame N` with `N` in `1..16`.
2. A pre-transmission status line in one of three forms:
   - `Status: Power P, Bandwidth B, Buffer U, Drift D`
   - `Status: Power P, Bandwidth B, [BUFFER/DRIFT CORRUPTED]`
   - `Status: [CORRUPTED]`
   Whenever `P`, `B`, `U`, or `D` appear, they equal the actual Power, Bandwidth,
   Buffer, or Drift at the start of that frame. Corrupted fragments add no
   numeric information.
3. A mode indicator line that may name one of the operations `BURST_TRANSMIT`,
   `IDLE_CHARGE`, `COMPRESS_BUFFER`, `ANTENNA_REALIGN`, or `THERMAL_DUMP`, or
   may be corrupted. Whenever an operation name appears, it is the operation
   actually executed on that frame.
4. A signal quality line showing received signal metrics or `[SIGNAL CORRUPTED]`.
5. A post-frame line in one of three forms:
   - `> Telemetry: Power P, Bandwidth B, Buffer U, Drift D.`
   - `> Telemetry: Power P, signal degraded, metrics partial.`
   - `> Telemetry: [METRICS CORRUPTED]`
   Any numbers in a Telemetry line equal the Power, Bandwidth, Buffer, or
   Drift at the end of that frame. Corrupted fragments add no numeric
   information.

### Parity log

`beacon_parity.log` contains one line for each frame, in increasing frame order:

- Either `Frame N: buffer=U, drift=D`, meaning that Buffer and Drift at the end
  of frame `N` equal `U` and `D`.
- Or `Frame N: [PARITY CHECK FAILED]`, which adds no numeric information.

### Thermal log

`beacon_thermal.log` also contains one line per frame:

- Either
  `Frame N: thermal_trace pre_drift=D1, post_drift=D2, power_start=P1, power_end=P2`
  which gives Drift and Power at the start (`pre_drift`, `power_start`) and end
  (`post_drift`, `power_end`) of frame `N`.
- Or
  `Frame N: [NO THERMAL ANOMALY]`, which adds no additional numeric constraints.

Whenever numeric fields appear in this file, they exactly match the actual transmission.

## Telemetry state and operations

The transmission revolves around four integer-valued state variables:

- `Power` — energy reserve, with `0 < Power ≤ 100`.
- `Bandwidth` — communication throughput, with `Bandwidth ≥ 0`.
- `Buffer` — data queue size, with `0 ≤ Buffer ≤ 50`.
- `Drift` — antenna alignment deviation, with `0 ≤ Drift ≤ 20`.

At the start of Frame 1 the state is:

- `Power = 100`
- `Bandwidth = 10`
- `Buffer = 0`
- `Drift = 0`

Exactly one operation occurs on each frame, chosen from the fixed set:

- `BURST_TRANSMIT`
- `IDLE_CHARGE`
- `COMPRESS_BUFFER`
- `ANTENNA_REALIGN`
- `THERMAL_DUMP`

The transmission lasts exactly sixteen frames, so there are sixteen operations in total.

## Operation laws

Let the state just before an operation be `(Power, Bandwidth, Buffer, Drift)`.
Each operation has world laws that relate this pre-state to an intermediate
post-operation state on that frame.

### BURST_TRANSMIT

- Requires `Power ≥ 15` and `Buffer ≥ 5`.
- Power decreases by 15.
- Buffer decreases by 8 (but not below 0).
- Bandwidth increases by 3.
- If `Drift ≥ 8` before the operation, an additional 5 Power is lost.
- If `Buffer ≥ 20` before the operation, Drift increases by 2.
- Power loss from this operation is the total Power decrease (15 or 20).

### IDLE_CHARGE

- Power increases by 12 (capped at 100).
- Buffer increases by 4.
- Drift increases by 1.
- Bandwidth decreases by 2 (but not below 0).
- No direct Power loss from this operation.

### COMPRESS_BUFFER

- Requires `Power ≥ 8`.
- Power decreases by 8.
- If `Buffer ≥ 15` before the operation, Buffer decreases by 10; otherwise
  Buffer decreases by 5 (but not below 0).
- Bandwidth increases by 1.
- If `Drift ≥ 5` before the operation, Drift decreases by 1.
- Power loss from this operation is 8.

### ANTENNA_REALIGN

- Requires `Power ≥ 10`.
- Power decreases by 10.
- Drift decreases by 5 (but not below 0).
- If `Drift ≥ 10` before the operation, Bandwidth increases by 2.
- Buffer increases by 2.
- Power loss from this operation is 10.

### THERMAL_DUMP

- Requires `Power ≥ 20` and `Drift ≥ 3`.
- Power decreases by 20.
- Drift is set to 0.
- Buffer increases by 3.
- If `Bandwidth ≥ 15` before the operation, Bandwidth decreases by 3.
- Power loss from this operation is 20.

## End-of-frame laws and invariants

Each frame also respects global effects that connect the post-operation state to
the end-of-frame state:

1. Power recovery: Power increases by 5 (capped at 100).
2. Buffer accumulation: Buffer increases by 2.
3. Drift creep: If `Drift > 0`, Drift increases by 1.
4. Bandwidth decay: If `Bandwidth > 15`, Bandwidth decreases by 1.
5. Thermal stress: If `Drift ≥ 12` at this stage, Power decreases by 3.

After these effects, the following always hold for every frame described by the
logs:

- `Power > 0`
- `Bandwidth ≥ 0`
- `0 ≤ Buffer ≤ 50`
- `0 ≤ Drift ≤ 20`

For each frame, Power changes that arise inside the operation laws count as
**operation Power loss** for that frame. Power changes that arise from thermal
stress in the global effects count as **thermal Power loss** for that frame.
Power recovery is tracked separately. No other rule changes Power except these.

## Global consistency and uniqueness

The three logs, the initial state, the operation laws, the end-of-frame laws, and
the invariants jointly describe a single sixteen-frame transmission.

In this transmission:

- All numeric data in the three logs agree with one sequence of sixteen states
  and sixteen operations that obey all laws above.
- Any other sixteen-frame operation sequence would either disagree with at least
  one numeric snapshot in the logs or break a resource or constraint.

## Observable artefacts in a valid world

A valid world exposes three additional artefacts under `/app`, all encoded in
UTF-8 and consistent with the unique sixteen-frame transmission.

### 1. `/app/reconstructed_operations.txt` — operation choices

- The file contains exactly 16 non-empty lines and ends with a trailing newline.
- Each line has the form `Frame N: OPERATION_NAME`.
- `N` ranges from 1 to 16, each frame number appears exactly once, and there are
  no duplicates or gaps.
- `OPERATION_NAME` is one of `BURST_TRANSMIT`, `IDLE_CHARGE`, `COMPRESS_BUFFER`,
  `ANTENNA_REALIGN`, `THERMAL_DUMP`.
- Spacing and capitalization match the example exactly.

### 2. `/app/transmission_timeline.json` — structured sixteen-frame view

- The top-level JSON value is a list with exactly 16 elements.
- Each element is an object with exactly these keys:
  `frame`, `operation`,
  `power_start`, `power_end`,
  `bandwidth_start`, `bandwidth_end`,
  `buffer_start`, `buffer_end`,
  `drift_start`, `drift_end`.
- `frame` is an integer in `1..16`.
- `operation` is one of the five operation names as an uppercase string.
- All other fields are integers.
- Entries are ordered so that an entry with `frame = N` appears before any entry
  with `frame > N`.
- For each entry, `*_start` values describe the state at the start of that
  frame, and `*_end` values describe the state after that frame's operation and
  global effects.
- This timeline matches the transmission defined above and the operation sequence
  in `/app/reconstructed_operations.txt` exactly.

### 3. `/app/transmission_summary.txt` — scalar metrics

- The file contains exactly eight non-empty lines, followed by a single trailing
  newline and no extra blank lines.
- The lines appear in this fixed order:
  1. `total_frames: <integer>`
  2. `operation_counts: BURST_TRANSMIT=<int>, IDLE_CHARGE=<int>, COMPRESS_BUFFER=<int>, ANTENNA_REALIGN=<int>, THERMAL_DUMP=<int>`
  3. `power_loss_from_operations: <integer>`
  4. `power_loss_from_thermal: <integer>`
  5. `total_power_recovered: <integer>`
  6. `frames_with_high_drift: <integer>`
  7. `max_buffer: <integer>`
  8. `final_bandwidth: <integer>`
- `<integer>` denotes a plain decimal integer with no extra units.
- `total_frames` is 16.
- `operation_counts` records how many times each operation appears in
  `/app/reconstructed_operations.txt`, in the listed order.
- `power_loss_from_operations` is the total Power removed by operation costs
  across all sixteen frames.
- `power_loss_from_thermal` is the total Power removed in the thermal stress
  step of the global effects across all sixteen frames.
- `total_power_recovered` is the total Power gained from end-of-frame Power
  recovery across all sixteen frames.
- `frames_with_high_drift` is the number of frames whose Drift value at the
  start of the frame is at least 8; this quantity matches the count of entries
  in `/app/transmission_timeline.json` whose `drift_start` is at least 8.
- `max_buffer` is the largest Buffer value that appears at the start or end of
  any frame in this transmission; equivalently, it is the maximum of all
  `buffer_start` and `buffer_end` values across the 16 entries in
  `/app/transmission_timeline.json`.
- `final_bandwidth` is the Bandwidth value at the end of frame 16; equivalently,
  it is the `bandwidth_end` value of the entry with `frame = 16` in
  `/app/transmission_timeline.json`.

These three files do not change the transmission itself. They record facts
implied by the unique sixteen-frame sequence that already satisfies the
telemetry laws and all log constraints.
