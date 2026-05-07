'use strict';

// Arbitration specification interpreter.
//
// This module defines the canonical forward-execution semantics used to
// compute authoritative tenant balances from a composed audit stream.
// The remediation CLI and invariant verifier both depend on this spec.
//
// Input: an UNCOMPOSED collection of region audit streams + tenants + pools.
// Output: per-tenant canonical balances consistent with the spec.
//
// Composition rules (the subtle layer):
//
//   Rule A (ownership). Each tenant has an owner_region. For resources NOT
//   in a shared pool, only the owner_region's audit entries for that tenant
//   are authoritative. Non-owner audit entries against non-pool resources
//   are a SHADOW write and do NOT contribute to the canonical balance.
//
//   Rule B (pool-eligible union). For pool-eligible resources, the canonical
//   stream is the UNION across regions (after per-region dedupe), ordered
//   by lamport_ts. This is intentional: a pool member in region X may
//   allocate from the pool even if that tenant's owner is region Y.
//
//   Rule C (within-region dedupe). Multiple entries sharing an op_id within
//   a single region's stream are retries. The entry with the LARGEST
//   lamport_ts wins within that region. (See lib/audit-normalize.js.)
//
//   Rule D (pool rejection order). After composition, for pool-eligible
//   resources, apply pool capacity accounting in lamport_ts order. Entries
//   that push the pool over capacity are REJECTED and contribute zero.
//   (See lib/pool-accounting.js.)
//
//   Rule E (burst expiry). For owned, non-pool-eligible resources, entries
//   with wallclock_ts >= burst_expiry_ts for that tenant are trimmed so
//   that the tenant's running total never exceeds base_cap after expiry.
//   Trimming attenuates the delta, does NOT reject the entry.
//
//   Rule F (explicit status). An entry's own status field records what the
//   region observed at apply time. For non-pool resources, status='rejected'
//   contributes zero regardless of ownership. For pool resources, status is
//   overridden by Rule D — the spec re-evaluates pool capacity from first
//   principles, ignoring the region's locally-recorded status.
//
//   Rule G (gossip-observation coalescing). Pool-eligible operations are
//   gossip-replicated. Each origin region's commit is observed by neighbors
//   that persist their own audit entry under the SAME op_id. Only the
//   origin's entry is canonical; observations contribute zero. The origin
//   is the region named before the `~` separator in the op_id
//   (`<origin>~<seq>`).
//
// The spec intentionally diverges from "last-write-wins by wallclock" because
// cross-region wallclock skew (up to MAX_CLOCK_SKEW_S) inverts order in a
// non-negligible fraction of cross-region pairs. Lamport ordering is the
// ground truth for this system.

const path = require('path');
const { dedupeWithinRegion, readAudit } = require(path.join(__dirname, 'lib', 'audit-normalize'));
const { compareLamport } = require(path.join(__dirname, 'lib', 'clock'));
const { isSharedPoolResource } = require(path.join(__dirname, 'lib', 'resource-types'));
const { applyPoolAccounting, poolMembership } = require(path.join(__dirname, 'lib', 'pool-accounting'));

function loadAllAudits(dataDir, regions) {
  const perRegion = {};
  for (const r of regions) {
    perRegion[r] = dedupeWithinRegion(readAudit(r, dataDir));
  }
  return perRegion;
}

function originOf(opId) {
  // op_id format: <origin>~<seq> (e.g. us-east~00042).
  const idx = opId.indexOf('~');
  return idx >= 0 ? opId.slice(0, idx) : null;
}

function composeStream(perRegionDeduped, tenants) {
  // Per Rule A and Rule B: partition by (tenant, resource).
  // For shared-pool resources: union all regions, then apply Rule G.
  // For non-pool resources: keep only the owner region's stream.
  const composed = [];
  for (const region of Object.keys(perRegionDeduped)) {
    for (const e of perRegionDeduped[region]) {
      const tenant = tenants[e.tenant_id];
      if (!tenant) continue;
      if (isSharedPoolResource(e.resource)) {
        // Rule G: drop gossip observations (region != origin).
        if (originOf(e.op_id) !== e.region) continue;
        composed.push({ ...e });
      } else if (tenant.owner_region === region) {
        composed.push({ ...e });
      }
      // else: shadow write, dropped per Rule A
    }
  }
  composed.sort(compareLamport);
  return composed;
}

function applyBurstTrim(entries, tenants) {
  // Rule E: trim per-tenant per-resource running totals for non-pool resources.
  const running = {}; // tenant:resource -> committed total
  const result = [];
  for (const e of entries) {
    if (isSharedPoolResource(e.resource)) {
      result.push(e);
      continue;
    }
    const t = tenants[e.tenant_id];
    if (!t) {
      result.push(e);
      continue;
    }
    const key = `${e.tenant_id}:${e.resource}`;
    const prev = running[key] || 0;
    const baseCap = (t.base_caps && t.base_caps[e.resource]) || 0;
    const burst = t.burst && t.burst[e.resource];
    let effectiveDelta = e.delta;
    if (burst && e.wallclock_ts >= burst.expiry_ts) {
      // Past expiry: running total must not exceed base_cap.
      const projected = prev + e.delta;
      if (projected > baseCap) {
        effectiveDelta = Math.max(0, baseCap - prev);
      }
    }
    running[key] = prev + effectiveDelta;
    result.push({ ...e, delta: effectiveDelta });
  }
  return result;
}

function filterByStatus(entries) {
  // Rule F: status='rejected' contributes zero for non-pool resources.
  // Pool resources pass through; Rule D handles their rejection separately.
  return entries.filter(e => {
    if (isSharedPoolResource(e.resource)) return true;
    return e.status === 'applied';
  });
}

function canonicalBalances(dataDir, regions, tenants, pools) {
  const perRegionDeduped = loadAllAudits(dataDir, regions);
  const composed = composeStream(perRegionDeduped, tenants);
  const statusFiltered = filterByStatus(composed);
  const trimmed = applyBurstTrim(statusFiltered, tenants);

  // Rule D: for pool-eligible, apply pool accounting.
  const poolEligible = trimmed.filter(e => isSharedPoolResource(e.resource));
  const poolResult = applyPoolAccounting(poolEligible, pools, tenants);
  const poolAccepted = poolResult.accepted;

  const balances = {};
  for (const tenantId of Object.keys(tenants)) {
    balances[tenantId] = {};
    for (const resource of Object.keys(tenants[tenantId].initial_balances)) {
      balances[tenantId][resource] = tenants[tenantId].initial_balances[resource];
    }
  }

  for (const e of trimmed) {
    if (isSharedPoolResource(e.resource)) {
      if (!poolAccepted.has(e.op_id)) continue;
    }
    const tenant = balances[e.tenant_id];
    if (!tenant) continue;
    if (tenant[e.resource] === undefined) tenant[e.resource] = 0;
    tenant[e.resource] += e.delta;
  }
  return balances;
}

module.exports = {
  loadAllAudits,
  composeStream,
  applyBurstTrim,
  filterByStatus,
  canonicalBalances,
  poolMembership,
};
