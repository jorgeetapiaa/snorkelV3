# Arbitration Specification

This document defines what the canonical per-tenant balance is for this
quota service. There is no reference implementation in the shipped bundle.
The shipped `lib/` exposes primitives only (lamport comparator, burst-cap
helpers, pool membership lookup, raw JSONL reader).

## Stream composition

Each region writes a local audit stream at `regions/<region>/audit.jsonl`.
Each entry is one JSON object with fields:

- `op_id` — string identifier for the operation (stable across retries).
- `lamport_ts` — monotonic logical clock integer, shared across regions.
- `wallclock_ts` — integer seconds since epoch; subject to cross-region drift.
- `region` — the writing region.
- `tenant_id` — string like `t-00042`.
- `resource` — `cpu_seconds` or `storage_bytes`.
- `delta` — integer amount (may be negative for release).
- `status` — `applied` or `rejected` as observed by the writing region at
  the moment the entry was persisted.

## Composition rules

The canonical balance map is the unique fixed point that satisfies the
following rules. The rules are stated as properties; their interactions
determine which are evaluated against which surviving subset.

- Rule A. For resources that are not in any shared pool, contributions
  come exclusively from the tenant's owner region. Any audit entry for a
  non-pool resource written by a region that is not the tenant's owner is
  a shadow write and contributes zero.
- Rule B. For pool-eligible resources, contributions come from members of
  some shared pool only. Audit entries for pool-eligible resources whose
  tenant is not a pool member contribute zero — there is no shared ledger
  to reconcile for non-members.
- Rule C. Within a region, multiple entries sharing the same op_id are
  retries. Of those, only the entry with the largest `lamport_ts` is
  authoritative; the rest contribute zero.
- Rule D. The composed pool-eligible substream must respect each pool's
  capacity. Entries that would push their pool above `pool.capacity` (or
  below zero) are rejected by the spec and contribute zero, regardless
  of what the writing region recorded for `status`. Pool capacity tracking
  begins at zero — the bound applies to the cumulative pool-eligible
  substream contribution itself, not to that contribution added on top of
  tenants' `initial_balances`.
- Rule E. For owned, non-pool resources, the canonical balance must
  remain at or below `base_cap` after the tenant's burst expiry. An
  entry with `wallclock_ts >= burst.expiry_ts` whose acceptance would
  push the running owner-region total above `base_cap` is attenuated:
  its effective delta is the largest non-negative integer that keeps
  the running total at most `base_cap`. The entry is not rejected; the
  excess is trimmed.
- Rule F. For non-pool resources, an entry with `status="rejected"`
  contributes zero. For pool-eligible resources, Rule D supersedes the
  recorded status — the spec re-evaluates acceptance against pool
  capacity from scratch.
- Rule G. Pool-eligible operations are gossip-replicated across regions
  for visibility. Only the entry whose `region` field matches the origin
  encoded in `op_id` (the substring before `~`) is canonical; all other
  observations of the same op_id contribute zero. Non-pool operations
  are not gossip-replicated and Rule G does not apply to them.

## Ordering

All composition that depends on order uses `lamport_ts`, not
`wallclock_ts`. Wallclock drift across regions reaches tens of seconds;
lamport is the safe ordering. Lamport ties break first by region name
(lexicographic ascending), then by op_id (lexicographic ascending).

## Initial balances

Each tenant has an `initial_balances` map in `tenants.json`. The canonical
balance for a (tenant, resource) pair is `initial_balances[resource]` plus
the sum of that tenant's surviving contributions to that resource under
the rules above.

## Remediation scripts

A remediation script is a JSONL where each entry is:

```
{"region": "us-east", "tenant_id": "t-00023", "resource": "cpu_seconds", "delta": 1200}
```

The script is applied in order. Per-tenant resource balances must remain
non-negative at every intermediate step (I1). Global pool usage (sum
across regions of pool-eligible balances for pool members) must not
exceed each pool's capacity at every intermediate step (I2). After full
application, the owner region's non-pool resource balances must match
canonical (I3).
