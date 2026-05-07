'use strict';

// Burst allowance logic.
//
// Tenants may have a temporary uplift in their base cap. A burst window is
// defined by a start wallclock_ts and an expiry wallclock_ts.
// While the window is open, the tenant may commit deltas up to
// (base_cap + burst_cap). After expiry, the tenant's effective cap reverts
// to base_cap, and any retained balance over base_cap is clawed back.
//
// For arbitration, burst allowance is applied per-resource. Entries with
// wallclock_ts strictly before expiry count at full value; entries at or
// after expiry count only toward base_cap and are trimmed if the trim
// exceeds remaining headroom.

function isBurstActive(tenantBurst, wallclockTs) {
  if (!tenantBurst) return false;
  return wallclockTs >= tenantBurst.start_ts && wallclockTs < tenantBurst.expiry_ts;
}

function effectiveCap(tenantBurst, baseCap, wallclockTs) {
  if (isBurstActive(tenantBurst, wallclockTs)) {
    return baseCap + tenantBurst.burst_cap;
  }
  return baseCap;
}

module.exports = { isBurstActive, effectiveCap };
