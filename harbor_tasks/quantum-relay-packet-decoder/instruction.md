# Quantum Relay Packet Decoder — World Spec

This task describes a single sixteen-cycle transmission session through a quantum
relay network. The session is fully described by three immutable logs in `/app`
and three observable artefacts that also live in `/app`.

## Network logs (read-only)

The world exposes three fixed telemetry logs whose bytes never change:

- `/app/relay_primary_log.txt` — main transmission log.
- `/app/relay_checksum_log.txt` — checksum verification log.
- `/app/relay_timing_log.txt` — entropy timing log.

The exact contents of these files define all numeric constraints for this session.

### Primary transmission log

`relay_primary_log.txt` contains exactly sixteen blocks of four lines:

1. `Cycle N` with `N` in `1..16`.
2. A start-of-cycle status line in one of three forms:
   - `Status: Buffer B/20, Signal S%, Queue Q, Entropy E`
   - `Status: Buffer B/20, Signal S%, [QUEUE/ENTROPY CORRUPTED]`
   - `Status: [TELEMETRY CORRUPTED]`
   Whenever `B`, `S`, `Q`, or `E` appear, they equal the actual Buffer, Signal,
   Queue, or Entropy at the start of that cycle. Corrupted fragments add no
   numeric information.
3. A narrative line that may name one of the packet types `SYNC`, `DATA`, `ACK`,
   `RETRY`, or `FLUSH`, or may be corrupted. Whenever a packet type name appears,
   it is the packet actually transmitted on that cycle.
4. A result line in one of two forms:
   - `>> Result: Buffer B/20, Signal S%, Queue Q, Entropy E`
   - `>> Result: [METRICS CORRUPTED]`
   Any numbers in a result line equal the Buffer, Signal, Queue, or Entropy at
   the end of that cycle. Corrupted fragments add no numeric information.

### Checksum log

`relay_checksum_log.txt` contains one line for each cycle, in increasing order:

- Either `Cycle N: queue=Q, entropy=E`, meaning that Queue and Entropy at the
  end of cycle `N` equal `Q` and `E`.
- Or `Cycle N: [CHECKSUM VERIFICATION FAILED]`, which adds no numeric information.

### Timing log

`relay_timing_log.txt` also contains one line per cycle:

- Either
  `Cycle N: entropy_trace pre=P, post=Q, buffer_start=B1, buffer_end=B2`
  which gives Buffer and Entropy at the start (`buffer_start`, `pre`) and end
  (`buffer_end`, `post`) of cycle `N`.
- Or
  `Cycle N: [NO ELEVATED ENTROPY RECORDED]`, which adds no additional numeric
  constraints.

Whenever numeric fields appear in this file, they exactly match the actual session.

## Network state and packets

The session revolves around four integer-valued state variables:

- `Buffer` — packet buffer capacity, with `0 ≤ Buffer ≤ 20`.
- `Signal` — signal quality percentage, with `0 ≤ Signal ≤ 100`.
- `Queue` — queued packets awaiting retry, with `0 ≤ Queue ≤ 8`.
- `Entropy` — quantum entropy index, with `0 ≤ Entropy ≤ 15`.

At the start of Cycle 1 the state is:

- `Buffer = 10`
- `Signal = 50`
- `Queue = 2`
- `Entropy = 3`

Exactly one packet is transmitted on each cycle, chosen from the fixed set:

- `SYNC`
- `DATA`
- `ACK`
- `RETRY`
- `FLUSH`

The session lasts exactly sixteen cycles, so there are sixteen packets in total.

## Packet laws

Let the state just before a packet be `(Buffer, Signal, Queue, Entropy)`. Each
packet has world laws that relate this pre-state to an intermediate post-packet
state on that cycle.

### SYNC

- Requires `Buffer ≥ 2`.
- Buffer decreases by 2.
- Signal gain equals 15, except if `Entropy ≥ 8` before the packet, in which
  case signal gain equals 10.
- Signal increases by the gain and is clamped to at most 100.
- Entropy decreases by 2 but never below 0.
- Latency cost is 1.

### DATA

- Requires `Buffer ≥ 3`.
- Requires `Signal ≥ 20`.
- Buffer decreases by 3.
- Base throughput is 4.
- If `Signal ≥ 60` before the packet, throughput increases by 2.
- If `Queue > 0` before the packet, Queue decreases by 1 and throughput
  increases by 1.
- Signal decreases by 5 but never below 0.
- Entropy gain equals 2, except if `Signal < 40` before the packet, in which
  case entropy gain equals 3.
- Entropy increases by the gain and is clamped to at most 15.
- Latency cost is 2.

### ACK

- Requires `Buffer ≥ 1`.
- Buffer decreases by 1.
- Queue reduction equals 2, except if `Signal ≥ 50` before the packet, in which
  case queue reduction equals 3.
- Queue decreases by the reduction but never below 0.
- Entropy decreases by 1 but never below 0.
- Latency cost is 1.

### RETRY

- Requires `Queue ≥ 1`.
- Base buffer cost is 2.
- If `Entropy ≥ 10` before the packet, buffer cost increases by 1 and Signal
  decreases by 10 (but never below 0).
- Requires `Buffer ≥ buffer cost`.
- Buffer decreases by the buffer cost.
- Queue decreases by 1.
- Entropy increases by 3 and is clamped to at most 15.
- Latency cost is 3.

### FLUSH

- Base signal cost is 8.
- If `Entropy ≥ 6` before the packet, signal cost increases by 4.
- Requires `Signal ≥ signal cost`.
- Signal decreases by the signal cost.
- Buffer increases by 5 and is clamped to at most 20.
- Queue increases by 1 and is clamped to at most 8.
- Entropy decreases by 1 but never below 0.
- Latency cost is 2.

## End-of-cycle laws and invariants

Each cycle also respects global effects that connect the post-packet state to
the end-of-cycle state:

1. Buffer regeneration: Buffer increases by 1 and is clamped to at most 20.
2. Entropy signal degradation: whenever Entropy is at least 10 at this stage,
   Signal decreases by 3 (but never below 0).
3. Queue entropy buildup: whenever Queue is at least 5 at this stage, Entropy
   increases by 1 (clamped to at most 15).
4. Signal stabilisation: whenever Signal is at least 70 and Entropy is greater
   than 0 at this stage, Entropy decreases by 1.

After these effects, the following always hold for every cycle described by the
logs:

- `0 ≤ Buffer ≤ 20`
- `0 ≤ Signal ≤ 100`
- `0 ≤ Queue ≤ 8`
- `0 ≤ Entropy ≤ 15`

For each cycle, the throughput is that cycle's throughput value (only non-zero
for DATA packets). The latency cost is that cycle's latency cost value.

## Global consistency and uniqueness

The three logs, the initial state, the packet laws, the end-of-cycle laws, and
the invariants jointly describe a single sixteen-cycle session.

In this session:

- All numeric data in the three logs agree with one sequence of sixteen states
  and sixteen packets that obey all laws above.
- Any other sixteen-cycle packet sequence would either disagree with at least
  one numeric snapshot in the logs or break a resource constraint.

## Observable artefacts in a valid world

A valid world exposes three additional artefacts under `/app`, all encoded in
UTF-8 and consistent with the unique sixteen-cycle session.

### 1. `/app/reconstructed_packets.txt` — packet choices

- The file contains exactly 16 non-empty lines and ends with a trailing newline.
- Each line has the form `Cycle N: PACKET_TYPE`.
- `N` ranges from 1 to 16, each cycle number appears exactly once, and there are
  no duplicates or gaps.
- `PACKET_TYPE` is one of `SYNC`, `DATA`, `ACK`, `RETRY`, `FLUSH`.
- Spacing and capitalization match the example exactly.

### 2. `/app/transmission_timeline.json` — structured sixteen-cycle view

- The top-level JSON value is a list with exactly 16 elements.
- Each element is an object with exactly these keys:
  `cycle`, `packet`,
  `buffer_start`, `buffer_end`,
  `signal_start`, `signal_end`,
  `queue_start`, `queue_end`,
  `entropy_start`, `entropy_end`.
- `cycle` is an integer in `1..16`.
- `packet` is one of the five packet names as an uppercase string.
- All other fields are integers.
- Entries are ordered so that an entry with `cycle = N` appears before any entry
  with `cycle > N`.
- For each entry, `*_start` values describe the state at the start of that
  cycle, and `*_end` values describe the state after that cycle's packet and
  global effects.
- This timeline matches the session defined above and the packet sequence in
  `/app/reconstructed_packets.txt` exactly.

### 3. `/app/transmission_summary.txt` — scalar metrics

- The file contains exactly six non-empty lines, followed by a single trailing
  newline and no extra blank lines.
- The lines appear in this fixed order:
  1. `total_cycles: <integer>`
  2. `packet_counts: SYNC=<int>, DATA=<int>, ACK=<int>, RETRY=<int>, FLUSH=<int>`
  3. `total_throughput: <integer>`
  4. `total_latency_cost: <integer>`
  5. `cycles_high_entropy: <integer>`
  6. `max_queue_depth: <integer>`
- `<integer>` denotes a plain decimal integer with no extra units.
- `total_cycles` is 16.
- `packet_counts` records how many times each packet appears in
  `/app/reconstructed_packets.txt`, in the listed order.
- `total_throughput` is the sum of throughput values across all sixteen cycles.
- `total_latency_cost` is the sum of latency cost values across all sixteen cycles.
- `cycles_high_entropy` is the number of cycles where Entropy at the start or
  end of that cycle is at least 5; this quantity matches the count of entries in
  `/app/transmission_timeline.json` where either `entropy_start ≥ 5` or
  `entropy_end ≥ 5`.
- `max_queue_depth` is the largest Queue value that appears at the start or end
  of any cycle in this session; equivalently, it is the maximum of all
  `queue_start` and `queue_end` values across the 16 entries in
  `/app/transmission_timeline.json`.

These three files do not change the session itself. They record facts implied by
the unique sixteen-cycle sequence that already satisfies the packet laws and all
log constraints.
