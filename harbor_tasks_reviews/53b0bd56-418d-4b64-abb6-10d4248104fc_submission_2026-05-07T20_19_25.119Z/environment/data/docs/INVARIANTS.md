# Post-Remediation Invariants

After a remediation script is applied in full to all regions:

- I1. For every (region, tenant_id, resource) triple, balance >= 0. This
  must hold at every intermediate step of application, not only at the end.

- I2. For every shared pool, the global sum of pool-eligible balances for
  the pool's members across all regions is <= pool.capacity. This must hold
  at every intermediate step.

- I3. For every tenant and every resource, the owner region's balance
  equals the canonical balance computed by the arbitration spec, and
  every non-owner region's balance is zero.

The chaos harness applies the remediation under several randomized
per-region interleavings and re-verifies I1-I3 after each run. A robust
remediation script satisfies all three invariants under every interleaving.
