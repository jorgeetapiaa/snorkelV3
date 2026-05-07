'use strict';

// Shared pool capacity accounting.
//
// A shared pool is a group of tenants that collectively draw from a fixed
// capacity. Each allocation against a pool-eligible resource contributes to
// the pool's running usage. When the pool is over capacity, the arbitration
// spec rejects the OLDEST entry (by lamport_ts) whose cumulative contribution
// pushed the pool over cap, preserving the others.
//
// This differs from wallclock-based rejection: two writes from different
// regions may have close wallclock_ts but different lamport order, and the
// arbitration spec's rejection target follows lamport order.

function poolMembership(tenantId, pools) {
  for (const [poolId, pool] of Object.entries(pools)) {
    if (pool.members.includes(tenantId)) return { poolId, capacity: pool.capacity };
  }
  return null;
}

function applyPoolAccounting(orderedEntries, pools, tenants) {
  // Returns { accepted: Set<op_id>, rejected: Set<op_id> } for pool-eligible
  // entries only. Non-pool-eligible entries are neither accepted nor rejected
  // here; callers must union with their own result.
  const accepted = new Set();
  const rejected = new Set();
  const poolUsage = {};
  for (const p of Object.keys(pools)) poolUsage[p] = 0;

  for (const e of orderedEntries) {
    const tenant = tenants[e.tenant_id];
    if (!tenant) continue;
    const mem = poolMembership(e.tenant_id, pools);
    if (!mem) continue;
    const candidate = poolUsage[mem.poolId] + e.delta;
    if (candidate > mem.capacity) {
      rejected.add(e.op_id);
    } else if (candidate < 0) {
      // Releases that would push usage negative are rejected too — defensive.
      rejected.add(e.op_id);
    } else {
      poolUsage[mem.poolId] = candidate;
      accepted.add(e.op_id);
    }
  }
  return { accepted, rejected, poolUsage };
}

module.exports = { poolMembership, applyPoolAccounting };
