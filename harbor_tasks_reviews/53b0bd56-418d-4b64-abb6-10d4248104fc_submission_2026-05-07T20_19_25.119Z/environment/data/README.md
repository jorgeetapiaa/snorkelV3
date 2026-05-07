# Quota Arbitration Bundle

Three regions of a multi-tenant quota service have drifted out of sync
during a network partition incident. Each region carries a local audit
stream and a local snapshot of per-tenant balances. Your job is to
reconcile them against the arbitration specification described in
`docs/ARBITRATION-SPEC.md`.

## Layout

- `tenants.json` — tenant metadata (owner_region, base_caps, burst,
  initial_balances).
- `shared_pools.json` — shared pool definitions and capacities.
- `regions/<region>/state.json` — current per-tenant snapshot for each
  region.
- `regions/<region>/audit.jsonl` — region-local audit stream.
- `lib/` — thin primitives. `resource-types.js` tells you which resources
  are pool-eligible, `clock.js` exposes a lamport comparator,
  `burst-allowance.js` gives the effective cap helpers,
  `audit-normalize.js` reads raw JSONL, `pool-accounting.js` exposes
  pool membership lookup. None of these implement the composition rules
  (A–F) — that is the work.
- `tools/` — CLIs for remediation application, invariant verification,
  chaos replay, state inspection, and audit decoding. No forward
  arbitration CLI is shipped; composing the audit streams into canonical
  balances is the task.
- `docs/` — ARBITRATION-SPEC.md (prose spec, authoritative),
  AUDIT-FORMAT.md, INVARIANTS.md.

All tools are Node.js. Run them with `node tools/<name>.js`.
