'use strict';

// Burst allowance helpers.
//
// Tenants may have a temporary uplift in their base cap. A burst window is
// defined by a start wallclock_ts and an expiry wallclock_ts. Inside the
// window, the effective cap is base_cap + burst_cap. Outside, it is base_cap.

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
