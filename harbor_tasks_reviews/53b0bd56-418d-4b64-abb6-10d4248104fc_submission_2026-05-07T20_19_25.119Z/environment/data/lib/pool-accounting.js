'use strict';

// Pool membership lookup. Given a tenant id and the pool registry, returns
// the pool the tenant belongs to (poolId + capacity) or null if the tenant
// is not a pool member. Pool capacity accounting itself is NOT implemented
// here — callers must apply ARBITRATION-SPEC.md Rule D (rejection order by
// lamport_ts when a composed entry would push a pool above capacity).

function poolMembership(tenantId, pools) {
  for (const [poolId, pool] of Object.entries(pools)) {
    if (pool.members.includes(tenantId)) return { poolId, capacity: pool.capacity };
  }
  return null;
}

module.exports = { poolMembership };
