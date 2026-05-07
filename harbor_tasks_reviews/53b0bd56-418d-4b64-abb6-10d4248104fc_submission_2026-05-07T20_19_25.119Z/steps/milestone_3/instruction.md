Write /app/remediation.jsonl.

Post-remediation invariants are in /app/data/docs/INVARIANTS.md, with the arbitration rules in ARBITRATION-SPEC.md.

The file is newline-delimited JSON. Each line is one object with exactly four fields: region, tenant_id, resource, delta. region and tenant_id are strings, resource is cpu_seconds or storage_bytes, delta is a non-zero integer. The file has at least one line and fewer than 1500 lines. Each region+tenant_id+resource triple may appear at most once across the whole file.

Apply the file with /app/data/tools/remediation-cli.js. Once the full file has been applied, every region must hold its post-remediation target: the canonical balance in the owner region, zero in every non-owner region.

Two application orders must both succeed. Ordered application processes lines top to bottom. Chaos application splits the lines per region, shuffles each region's lines independently, and applies. Under both orders the per-tenant resource balance must stay non-negative at every intermediate step. Under ordered application the per-pool cumulative storage_bytes summed across pool members in every region must additionally stay inside the per-pool starting total at every intermediate step.
