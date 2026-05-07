"""Session-scoped bootstrap for the private arbitration oracle.

The oracle implementation (used only by tests to compute the expected canonical
balances) is materialized to a fresh temp directory at test start and exposed
via the `oracle_dir` fixture. The agent never sees these files at solve time:
/app/data/ ships only the prose spec and primitive helpers, so the composition
rules must be implemented by the agent.
"""

import tempfile
from pathlib import Path


_ARBITRATION_SPEC_JS = r"""'use strict';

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
  const composed = [];
  for (const region of Object.keys(perRegionDeduped)) {
    for (const e of perRegionDeduped[region]) {
      const tenant = tenants[e.tenant_id];
      if (!tenant) continue;
      if (isSharedPoolResource(e.resource)) {
        // Rule G: drop gossip observations (entries whose region != origin).
        if (originOf(e.op_id) !== e.region) continue;
        composed.push({ ...e });
      } else if (tenant.owner_region === region) {
        composed.push({ ...e });
      }
    }
  }
  composed.sort(compareLamport);
  return composed;
}

function applyBurstTrim(entries, tenants) {
  const running = {};
  const result = [];
  for (const e of entries) {
    if (isSharedPoolResource(e.resource)) { result.push(e); continue; }
    const t = tenants[e.tenant_id];
    if (!t) { result.push(e); continue; }
    const key = `${e.tenant_id}:${e.resource}`;
    const prev = running[key] || 0;
    const baseCap = (t.base_caps && t.base_caps[e.resource]) || 0;
    const burst = t.burst && t.burst[e.resource];
    let effectiveDelta = e.delta;
    if (burst && e.wallclock_ts >= burst.expiry_ts) {
      const projected = prev + e.delta;
      if (projected > baseCap) { effectiveDelta = Math.max(0, baseCap - prev); }
    }
    running[key] = prev + effectiveDelta;
    result.push({ ...e, delta: effectiveDelta });
  }
  return result;
}

function filterByStatus(entries) {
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

module.exports = { canonicalBalances, poolMembership };
"""


_AUDIT_NORMALIZE_JS = r"""'use strict';
const fs = require('fs');
const path = require('path');

function readAudit(region, dataDir) {
  const p = path.join(dataDir, 'regions', region, 'audit.jsonl');
  const text = fs.readFileSync(p, 'utf8');
  const out = [];
  for (const line of text.split('\n')) { const t = line.trim(); if (!t) continue; out.push(JSON.parse(t)); }
  return out;
}

function dedupeWithinRegion(entries) {
  const byOp = new Map();
  for (const e of entries) {
    const prev = byOp.get(e.op_id);
    if (!prev || e.lamport_ts > prev.lamport_ts) byOp.set(e.op_id, e);
  }
  return Array.from(byOp.values());
}

module.exports = { readAudit, dedupeWithinRegion };
"""


_POOL_ACCOUNTING_JS = r"""'use strict';

function poolMembership(tenantId, pools) {
  for (const [poolId, pool] of Object.entries(pools)) {
    if (pool.members.includes(tenantId)) return { poolId, capacity: pool.capacity };
  }
  return null;
}

function applyPoolAccounting(orderedEntries, pools, tenants) {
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
    if (candidate > mem.capacity) { rejected.add(e.op_id); }
    else if (candidate < 0) { rejected.add(e.op_id); }
    else { poolUsage[mem.poolId] = candidate; accepted.add(e.op_id); }
  }
  return { accepted, rejected, poolUsage };
}

module.exports = { poolMembership, applyPoolAccounting };
"""


_CLOCK_JS = r"""'use strict';
const MAX_CLOCK_SKEW_S = 45;
function compareLamport(a, b) {
  if (a.lamport_ts !== b.lamport_ts) return a.lamport_ts - b.lamport_ts;
  if (a.region !== b.region) return a.region < b.region ? -1 : 1;
  return a.op_id < b.op_id ? -1 : 1;
}
function compareWallclock(a, b) { return a.wallclock_ts - b.wallclock_ts; }
module.exports = { MAX_CLOCK_SKEW_S, compareLamport, compareWallclock };
"""


_RESOURCE_TYPES_JS = r"""'use strict';
const RESOURCES = Object.freeze({
  cpu_seconds: { unit: 'seconds', shared_pool_eligible: false },
  storage_bytes: { unit: 'bytes', shared_pool_eligible: true },
});
function isValidResource(name) { return Object.prototype.hasOwnProperty.call(RESOURCES, name); }
function isSharedPoolResource(name) { return RESOURCES[name] && RESOURCES[name].shared_pool_eligible; }
module.exports = { RESOURCES, isValidResource, isSharedPoolResource };
"""


_BURST_ALLOWANCE_JS = r"""'use strict';
function isBurstActive(tenantBurst, wallclockTs) {
  if (!tenantBurst) return false;
  return wallclockTs >= tenantBurst.start_ts && wallclockTs < tenantBurst.expiry_ts;
}
function effectiveCap(tenantBurst, baseCap, wallclockTs) {
  if (isBurstActive(tenantBurst, wallclockTs)) return baseCap + tenantBurst.burst_cap;
  return baseCap;
}
module.exports = { isBurstActive, effectiveCap };
"""


def _materialize() -> Path:
    root = Path(tempfile.mkdtemp(prefix="arbitration-oracle-"))
    lib = root / "lib"
    lib.mkdir(parents=True, exist_ok=True)
    (root / "arbitration_spec.js").write_text(_ARBITRATION_SPEC_JS)
    (lib / "audit-normalize.js").write_text(_AUDIT_NORMALIZE_JS)
    (lib / "pool-accounting.js").write_text(_POOL_ACCOUNTING_JS)
    (lib / "clock.js").write_text(_CLOCK_JS)
    (lib / "resource-types.js").write_text(_RESOURCE_TYPES_JS)
    (lib / "burst-allowance.js").write_text(_BURST_ALLOWANCE_JS)
    return root


ORACLE_ROOT: Path = _materialize()
ORACLE_SPEC_PATH = str((ORACLE_ROOT / "arbitration_spec.js").with_suffix(""))
ORACLE_RESOURCE_TYPES_PATH = str(
    (ORACLE_ROOT / "lib" / "resource-types.js").with_suffix("")
)
