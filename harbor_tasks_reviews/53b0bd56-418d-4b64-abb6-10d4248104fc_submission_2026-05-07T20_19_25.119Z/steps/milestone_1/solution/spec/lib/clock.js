'use strict';

// Logical (Lamport) clock helpers.
// Entries carry BOTH wallclock_ts (seconds) and lamport_ts (integer).
// Arbitration uses lamport_ts for total ordering across regions.
// Wallclock_ts is subject to cross-region drift up to MAX_CLOCK_SKEW_S seconds.

const MAX_CLOCK_SKEW_S = 45;

function compareLamport(a, b) {
  if (a.lamport_ts !== b.lamport_ts) return a.lamport_ts - b.lamport_ts;
  // Tie-break on region then op_id for determinism.
  if (a.region !== b.region) return a.region < b.region ? -1 : 1;
  return a.op_id < b.op_id ? -1 : 1;
}

function compareWallclock(a, b) {
  return a.wallclock_ts - b.wallclock_ts;
}

module.exports = { MAX_CLOCK_SKEW_S, compareLamport, compareWallclock };
