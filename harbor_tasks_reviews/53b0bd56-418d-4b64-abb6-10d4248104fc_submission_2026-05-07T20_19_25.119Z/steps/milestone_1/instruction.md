Three regions of a multi-tenant quota service drifted out of sync during a partition incident. Each region holds a local state snapshot under /app/data/regions/<region>/state.json and an audit stream at /app/data/regions/<region>/audit.jsonl. Reconcile them. The arbitration rules are written out in /app/data/docs/ARBITRATION-SPEC.md, with stream format details in AUDIT-FORMAT.md and post-remediation invariants in INVARIANTS.md. Thin primitives live in /app/data/lib/ and runtime utilities in /app/data/tools/.

Write /app/drifted_tenants.json.

The file is a JSON array sorted ascending by tenant_id, one entry per drifted tenant, no duplicates, never empty. A tenant is drifted when any region's current cpu_seconds or storage_bytes differs from that tenant's post-remediation target. The post-remediation target is the canonical balance in the owner region and zero in every non-owner region.

Each entry has exactly three fields: tenant_id, divergence_kind, affected_regions. affected_regions is the sorted set of regions whose current cpu_seconds or storage_bytes does not match that tenant's post-remediation target. divergence_kind is shadow if non-pool drift exists and any non-owner region has any drift, otherwise owner_stale if non-pool drift exists and only the owner region has any drift, otherwise pool_drift.
