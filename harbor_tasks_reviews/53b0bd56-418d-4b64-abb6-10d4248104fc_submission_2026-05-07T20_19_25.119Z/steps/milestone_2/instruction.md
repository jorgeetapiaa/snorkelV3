Write /app/canonical_state.json.

The arbitration rules are in /app/data/docs/ARBITRATION-SPEC.md, with stream format in AUDIT-FORMAT.md and thin primitives in /app/data/lib/.

The file is one JSON object whose keys are exactly the tenant_id values present in /app/data/tenants.json. Each value is itself an object with exactly two fields: cpu_seconds and storage_bytes. Both are non-negative integers, set to the canonical balance produced by the arbitration spec.

Across all members of any shared pool, the per-pool sum of storage_bytes must remain inside that pool's capacity.
