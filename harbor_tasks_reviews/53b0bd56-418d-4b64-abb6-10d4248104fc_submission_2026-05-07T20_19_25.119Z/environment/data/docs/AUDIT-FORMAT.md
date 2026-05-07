# Audit Stream Format

Each region's audit stream is a newline-delimited JSON file containing one
operation per line. Entries are NOT strictly ordered by lamport_ts on disk —
out-of-order arrival is possible due to late-arriving retries and backfills.

Example entry:

```
{"op_id":"us-east~04821","lamport_ts":11438,"wallclock_ts":1737412055,"region":"us-east","tenant_id":"t-00073","resource":"storage_bytes","delta":4096,"status":"applied"}
```

## Field notes

- `op_id` — format is `<region>~<seq>`. Same op_id may appear multiple
  times within the writing region (retry) with increasing `lamport_ts`.
- `lamport_ts` — a global monotonic counter. Across regions, two different
  op_ids may share the same lamport_ts (rare; break ties by region then
  op_id deterministically).
- `wallclock_ts` — local clock at the writing region. Expect drift up to
  45 seconds across regions. Do not order by this.
- `status` — `"applied"` or `"rejected"`. For pool-eligible resources the
  writing region's locally-observed status may differ from the spec's
  canonical status (see Rule D in ARBITRATION-SPEC.md).

## Cross-region op_ids

Op_ids encode the origin region before the `~` separator. An op that
originates in us-east always has op_id `us-east~*`.

Pool-eligible operations are gossip-replicated for visibility. When a
region commits a pool op, neighboring regions persist their own audit
entry for the same op_id — that entry's `region` field is the OBSERVING
region (not the origin), and its `wallclock_ts` is the observer's local
clock at gossip-receipt time (a few seconds after the origin write).
The op_id itself does not change across observations. Rule G in
ARBITRATION-SPEC.md tells the spec how to handle these duplicates.

Non-pool operations are not gossip-replicated. Their op_id and `region`
field always agree.

## Noise

- Roughly 18% of entries are retries (same op_id, later lamport_ts).
- Roughly 4% of entries are shadow writes from non-owner regions against
  non-pool resources; by Rule A they are ignored.
- Roughly 7% of entries are locally rejected (rate-limit, pool-overcap,
  tenant-suspended, etc.). See Rule D and Rule F for how the spec
  interprets these.
